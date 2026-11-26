from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, Query
from fastapi.responses import StreamingResponse
from datetime import datetime, timedelta, timezone
from typing import Optional
from bson import json_util
from bson.objectid import ObjectId
from pymongo.errors import DuplicateKeyError
from app.database import get_db, next_id
from app.security import get_current_user, require_developer, hash_password, verify_password, create_access_token
from app.config import get_settings
from app.services.statement_parser import parse_statement, fingerprint
from app.services.agent_tools import TOOL_REGISTRY, execute_tool
from pydantic import BaseModel, EmailStr, Field
from io import StringIO
import csv, json, re

router = APIRouter()
db = get_db()
now = lambda: datetime.now(timezone.utc).replace(tzinfo=None)

DEFAULT_EXPENSE = ["Food", "Groceries", "Travel", "Shopping", "Rent", "Bills", "Entertainment", "Healthcare", "Education", "Investments", "Subscriptions", "Other"]
DEFAULT_INCOME = ["Salary", "Freelance", "Business", "Investment Returns", "Refunds", "Other Income"]

def public_user(u): return {"id": u["id"], "name": u["name"], "email": u["email"], "role": u.get("role", "user"), "created_at": u["created_at"]}
def ensure_categories(user_id):
    for typ, names in [("expense", DEFAULT_EXPENSE), ("income", DEFAULT_INCOME)]:
        for name in names:
            db.categories.update_one({"user_id": user_id, "name": name, "transaction_type": typ}, {"$setOnInsert": {"id": next_id("categories"), "user_id": user_id, "name": name, "transaction_type": typ, "is_default": True, "created_at": now()}}, upsert=True)
def get_category(user_id, name, typ):
    name = name if name in (DEFAULT_EXPENSE + DEFAULT_INCOME) else ("Other" if typ == "expense" else "Other Income")
    c = db.categories.find_one({"user_id": user_id, "name": name, "transaction_type": typ})
    if not c:
        ensure_categories(user_id); c = db.categories.find_one({"user_id": user_id, "name": name, "transaction_type": typ})
    return c

def txn_response(t):
    if not t: return None
    out = {k: v for k, v in t.items() if k != "_id" and k != "fingerprint"}
    cat = db.categories.find_one({"id": t.get("category_id"), "user_id": t.get("user_id")})
    out["category"] = {"id": cat["id"], "name": cat["name"], "transaction_type": cat["transaction_type"]} if cat else None
    return out

def parse_period(period):
    today = now().replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "last_month":
        end = today.replace(day=1); start = (end - timedelta(days=1)).replace(day=1)
    elif period == "last_3_months": start = (today.replace(day=1) - timedelta(days=90)).replace(day=1); end = today + timedelta(days=1)
    elif period == "last_6_months": start = (today.replace(day=1) - timedelta(days=180)).replace(day=1); end = today + timedelta(days=1)
    elif period == "this_year": start = today.replace(month=1, day=1); end = today + timedelta(days=1)
    else: start = today.replace(day=1); end = today + timedelta(days=1)
    return start, end

def as_datetime(value):
    if isinstance(value, datetime): return value.replace(tzinfo=None)
    if isinstance(value, str):
        try: return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
        except Exception: pass
    raise HTTPException(400, "Invalid transaction date")

def user_transactions(user_id, start=None, end=None):
    q = {"user_id": user_id}
    if start or end:
        q["transaction_date"] = {}
        if start: q["transaction_date"]["$gte"] = start
        if end: q["transaction_date"]["$lt"] = end
    return list(db.transactions.find(q).sort("transaction_date", -1))

# ---------- Auth ----------
class RegisterIn(BaseModel): name: str; email: EmailStr; password: str = Field(min_length=8, max_length=72)
class LoginIn(BaseModel): email: EmailStr; password: str; role: str = "user"
@router.post("/auth/register")
def register(payload: RegisterIn):
    email = payload.email.lower().strip()
    if not payload.name.strip():
        raise HTTPException(400, "Name is required")
    if len(payload.password.encode("utf-8")) > 72:
        raise HTTPException(400, "Password must be at most 72 UTF-8 bytes")
    if db.users.find_one({"email": email}): raise HTTPException(409, "Email already registered")
    settings = get_settings(); role = "developer" if email in settings.developer_email_set else "user"
    user = {"id": next_id("users"), "name": payload.name.strip(), "email": email, "password_hash": hash_password(payload.password), "role": role, "created_at": now()}
    db.users.insert_one(user); ensure_categories(user["id"])
    db.ai_settings.update_one({"user_id": user["id"]}, {"$setOnInsert": {"user_id": user["id"], "provider": "ollama", "model": settings.ollama_model}}, upsert=True)
    return public_user(user)
@router.post("/auth/login")
def login(payload: LoginIn):
    user = db.users.find_one({"email": payload.email.lower().strip()})
    if not user or not verify_password(payload.password, user["password_hash"]): raise HTTPException(401, "Invalid email or password")
    if user.get("email") in get_settings().developer_email_set and user.get("role") != "developer":
        db.users.update_one({"id": user["id"]}, {"$set": {"role": "developer"}}); user["role"] = "developer"
    elif user.get("email") not in get_settings().developer_email_set and user.get("role") == "developer":
        db.users.update_one({"id": user["id"]}, {"$set": {"role": "user"}}); user["role"] = "user"
    requested_role = payload.role if payload.role in ("user", "developer") else "user"
    if requested_role != user.get("role", "user"):
        raise HTTPException(403, "This account is not enabled for the selected login type")
    token = create_access_token({"sub": str(user["id"]), "role": user.get("role", "user")})
    return {"access_token": token, "token_type": "bearer", "user": public_user(user)}
@router.get("/auth/me")
def me(user=Depends(get_current_user)): return public_user(user)
@router.post("/auth/logout")
def logout(): return {"message": "Logged out"}

# ---------- Payment methods ----------
DEFAULT_PAYMENT_METHODS = ["Credit Card", "Debit Card", "Cash", "UPI", "Bank Transfer", "Cheque", "Other"]


@router.get("/payment-methods")
def list_payment_methods(user=Depends(get_current_user)):
    custom = list(db.payment_methods.find({"user_id": user["id"]}, {"_id": 0, "user_id": 0}))
    custom_names = {item["name"].casefold() for item in custom}
    defaults = [
        {"id": None, "name": name, "is_default": True}
        for name in DEFAULT_PAYMENT_METHODS
        if name.casefold() not in custom_names
    ]
    return defaults + sorted(custom, key=lambda item: item["name"].lower())


@router.post("/payment-methods")
def create_payment_method(payload: dict, user=Depends(get_current_user)):
    name = str(payload.get("name", "")).strip()
    if not name or len(name) > 60:
        raise HTTPException(400, "Payment method name is required (maximum 60 characters)")
    if name.casefold() in {x.casefold() for x in DEFAULT_PAYMENT_METHODS}:
        raise HTTPException(409, "That payment method is already available by default")
    doc = {"id": next_id("payment_methods"), "user_id": user["id"], "name": name, "is_default": False, "created_at": now()}
    try:
        db.payment_methods.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(409, "Payment method already exists")
    return {"id": doc["id"], "name": doc["name"], "is_default": False}


@router.put("/payment-methods/{method_id}")
def update_payment_method(method_id: int, payload: dict, user=Depends(get_current_user)):
    item = db.payment_methods.find_one({"id": method_id, "user_id": user["id"]})
    if not item:
        raise HTTPException(404, "Custom payment method not found")
    name = str(payload.get("name", item["name"])).strip()
    if not name or len(name) > 60 or name.casefold() in {x.casefold() for x in DEFAULT_PAYMENT_METHODS}:
        raise HTTPException(400, "Choose a unique payment method name (maximum 60 characters)")
    try:
        db.payment_methods.update_one({"id": method_id, "user_id": user["id"]}, {"$set": {"name": name}})
    except DuplicateKeyError:
        raise HTTPException(409, "Payment method already exists")
    return {"id": method_id, "name": name, "is_default": False}


@router.delete("/payment-methods/{method_id}")
def delete_payment_method(method_id: int, user=Depends(get_current_user)):
    result = db.payment_methods.delete_one({"id": method_id, "user_id": user["id"]})
    if not result.deleted_count:
        raise HTTPException(404, "Custom payment method not found")
    return {"message": "Payment method deleted"}


# ---------- Categories ----------
@router.get("/categories")
def categories(transaction_type: Optional[str] = None, user=Depends(get_current_user)):
    ensure_categories(user["id"]); q = {"user_id": user["id"]}
    if transaction_type: q["transaction_type"] = transaction_type
    return [{k: c[k] for k in ["id", "name", "transaction_type", "is_default"]} for c in db.categories.find(q).sort("name", 1)]
@router.post("/categories")
def create_category(payload: dict, user=Depends(get_current_user)):
    name = str(payload.get("name", "")).strip(); typ = payload.get("transaction_type")
    if not name or typ not in ("income", "expense"): raise HTTPException(400, "Name and valid transaction_type are required")
    doc = {"id": next_id("categories"), "user_id": user["id"], "name": name, "transaction_type": typ, "is_default": False, "created_at": now()}
    try: db.categories.insert_one(doc)
    except DuplicateKeyError: raise HTTPException(409, "Category already exists")
    return {k: doc[k] for k in ["id", "name", "transaction_type", "is_default"]}
@router.put("/categories/{category_id}")
def update_category(category_id: int, payload: dict, user=Depends(get_current_user)):
    c = db.categories.find_one({"id": category_id, "user_id": user["id"]})
    if not c: raise HTTPException(404, "Category not found")
    name = str(payload.get("name", c["name"])).strip(); db.categories.update_one({"id": category_id, "user_id": user["id"]}, {"$set": {"name": name}})
    return {"id": category_id, "name": name, "transaction_type": c["transaction_type"], "is_default": c.get("is_default", False)}
@router.delete("/categories/{category_id}")
def delete_category(category_id: int, user=Depends(get_current_user)):
    if db.transactions.count_documents({"user_id": user["id"], "category_id": category_id}): raise HTTPException(400, "Category is in use")
    db.categories.delete_one({"id": category_id, "user_id": user["id"], "is_default": False}); return {"message": "Category deleted"}

# ---------- Transactions ----------
@router.get("/transactions")
def transactions(category_id: Optional[int] = None, transaction_type: Optional[str] = None, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None, min_amount: Optional[int] = None, max_amount: Optional[int] = None, search_query: Optional[str] = None, skip: int = 0, limit: int = 100, user=Depends(get_current_user)):
    q = {"user_id": user["id"]}
    skip = max(0, skip)
    limit = max(1, min(limit, 500))
    if category_id is not None: q["category_id"] = category_id
    if transaction_type: q["transaction_type"] = transaction_type
    if start_date or end_date:
        q["transaction_date"] = {}
        if start_date: q["transaction_date"]["$gte"] = start_date
        if end_date: q["transaction_date"]["$lte"] = end_date
    if min_amount is not None or max_amount is not None:
        q["amount_paise"] = {}
        if min_amount is not None: q["amount_paise"]["$gte"] = min_amount
        if max_amount is not None: q["amount_paise"]["$lte"] = max_amount
    if search_query: q["$or"] = [{"description": {"$regex": re.escape(search_query), "$options": "i"}}, {"merchant": {"$regex": re.escape(search_query), "$options": "i"}}]
    return [txn_response(t) for t in db.transactions.find(q).sort("transaction_date", -1).skip(skip).limit(limit)]
@router.post("/transactions")
def create_transaction(payload: dict, user=Depends(get_current_user)):
    typ = payload.get("transaction_type"); cat = db.categories.find_one({"id": payload.get("category_id"), "user_id": user["id"]})
    if not cat or cat["transaction_type"] != typ: raise HTTPException(400, "Valid category matching transaction type is required")
    doc = {"id": next_id("transactions"), "user_id": user["id"], "category_id": cat["id"], "amount_paise": int(payload.get("amount_paise", 0)), "transaction_type": typ, "description": str(payload.get("description", "")).strip(), "merchant": payload.get("merchant"), "transaction_date": as_datetime(payload.get("transaction_date")) if payload.get("transaction_date") else now(), "payment_method": payload.get("payment_method"), "notes": payload.get("notes"), "created_at": now(), "updated_at": now(), "source": "manual"}
    if doc["amount_paise"] <= 0 or not doc["description"]: raise HTTPException(400, "Positive amount and description are required")
    doc["fingerprint"] = fingerprint(user["id"], {"transaction_date": doc["transaction_date"], "amount_paise": doc["amount_paise"], "transaction_type": doc["transaction_type"], "description": doc["description"], "reference": ""})
    try:
        db.transactions.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(409, "This transaction appears to already exist")
    return txn_response(doc)
@router.get("/transactions/export/csv")
def export_transactions(user=Depends(get_current_user)):
    out = StringIO(); writer = csv.writer(out); writer.writerow(["Date", "Description", "Category", "Type", "Amount INR", "Merchant", "Payment Method", "Notes"])
    for t in user_transactions(user["id"]):
        cat = db.categories.find_one({"id": t["category_id"], "user_id": user["id"]})
        writer.writerow([t["transaction_date"].strftime("%Y-%m-%d"), t["description"], cat["name"] if cat else "", t["transaction_type"], f'{t["amount_paise"]/100:.2f}', t.get("merchant"), t.get("payment_method"), t.get("notes")])
    out.seek(0); return StreamingResponse(iter([out.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=transactions.csv"})
@router.get("/transactions/{transaction_id}")
def get_transaction(transaction_id: int, user=Depends(get_current_user)):
    t = db.transactions.find_one({"id": transaction_id, "user_id": user["id"]})
    if not t: raise HTTPException(404, "Transaction not found")
    return txn_response(t)
@router.put("/transactions/{transaction_id}")
def update_transaction(transaction_id: int, payload: dict, user=Depends(get_current_user)):
    allowed = {k: payload[k] for k in ["amount_paise", "category_id", "description", "merchant", "transaction_date", "payment_method", "notes"] if k in payload and payload[k] is not None}
    if "transaction_date" in allowed: allowed["transaction_date"] = as_datetime(allowed["transaction_date"])
    t = db.transactions.find_one({"id": transaction_id, "user_id": user["id"]})
    if not t: raise HTTPException(404, "Transaction not found")
    if "category_id" in allowed:
        new_category = db.categories.find_one({"id": allowed["category_id"], "user_id": user["id"]})
        if not new_category:
            raise HTTPException(404, "Category not found")
        if new_category["transaction_type"] != t["transaction_type"]:
            raise HTTPException(400, "Category type must match the transaction type")
    allowed["updated_at"] = now()
    merged = {**t, **allowed}
    allowed["fingerprint"] = fingerprint(user["id"], {"transaction_date": merged["transaction_date"], "amount_paise": merged["amount_paise"], "transaction_type": merged["transaction_type"], "description": merged["description"], "reference": merged.get("reference", "")})
    try:
        db.transactions.update_one({"id": transaction_id, "user_id": user["id"]}, {"$set": allowed})
    except DuplicateKeyError:
        raise HTTPException(409, "The updated transaction would duplicate another transaction")
    return txn_response(db.transactions.find_one({"id": transaction_id, "user_id": user["id"]}))
@router.delete("/transactions/{transaction_id}")
def delete_transaction(transaction_id: int, user=Depends(get_current_user)):
    result = db.transactions.delete_one({"id": transaction_id, "user_id": user["id"]})
    if not result.deleted_count: raise HTTPException(404, "Transaction not found")
    return {"message": "Transaction deleted"}

# ---------- Dashboard ----------
@router.get("/dashboard/summary")
def summary(period: str = "this_month", user=Depends(get_current_user)):
    start, end = parse_period(period); rows = user_transactions(user["id"], start, end)
    income = sum(t["amount_paise"] for t in rows if t["transaction_type"] == "income"); expense = sum(t["amount_paise"] for t in rows if t["transaction_type"] == "expense")
    return {"total_income_paise": income, "total_expenses_paise": expense, "net_balance_paise": income-expense, "estimated_savings_paise": income-expense, "savings_rate": round((income-expense)*100/income, 2) if income else 0}
@router.get("/dashboard/spending-trend")
def spending_trend(period: str = "this_month", user=Depends(get_current_user)):
    start, end = parse_period(period); rows = user_transactions(user["id"], start, end); by={}
    for t in rows:
        day=t["transaction_date"].strftime("%Y-%m-%d"); by.setdefault(day, {"date": day, "income_paise": 0, "expense_paise": 0}); by[day]["income_paise" if t["transaction_type"]=="income" else "expense_paise"] += t["amount_paise"]
    return [by[k] for k in sorted(by)]
@router.get("/dashboard/category-breakdown")
def category_breakdown(period: str = "this_month", user=Depends(get_current_user)):
    start,end=parse_period(period); rows=[t for t in user_transactions(user["id"],start,end) if t["transaction_type"]=="expense"]; totals={}
    for t in rows:
        c=db.categories.find_one({"id":t["category_id"],"user_id":user["id"]}); name=c["name"] if c else "Other"; totals[name]=totals.get(name,0)+t["amount_paise"]
    total=sum(totals.values()); return [{"category":k,"amount_paise":v,"percentage":round(v*100/total,2) if total else 0} for k,v in sorted(totals.items(),key=lambda x:x[1],reverse=True)]
@router.get("/dashboard/income-vs-expense")
def income_vs_expense(period: str = "this_month", user=Depends(get_current_user)):
    return spending_trend(period,user)
@router.get("/dashboard/top-categories")
def top_categories(limit: int = 5, period: str = "this_month", user=Depends(get_current_user)):
    return category_breakdown(period,user)[:max(1,min(limit,20))]
@router.get("/dashboard/recent-transactions")
def recent_transactions(limit: int = 5, user=Depends(get_current_user)):
    return [txn_response(t) for t in user_transactions(user["id"])[:max(1,min(limit,50))]]

# ---------- Budgets ----------
@router.get("/budgets")
def budgets(month: Optional[str] = None, user=Depends(get_current_user)):
    q={"user_id":user["id"]};
    if month: q["month"]=month
    return [{k:b.get(k) for k in ["id","amount_paise","category_id","month","created_at"]} for b in db.budgets.find(q).sort("month",-1)]
@router.post("/budgets")
def create_budget(payload: dict, user=Depends(get_current_user)):
    amount=int(payload.get("amount_paise",0)); month=str(payload.get("month", "")); cat=payload.get("category_id")
    if amount<=0 or not re.match(r"^\d{4}-\d{2}$",month): raise HTTPException(400,"Valid amount and YYYY-MM month required")
    if cat is not None and not db.categories.find_one({"id":cat,"user_id":user["id"]}): raise HTTPException(404,"Category not found")
    doc={"id":next_id("budgets"),"user_id":user["id"],"amount_paise":amount,"category_id":cat,"month":month,"created_at":now()}
    db.budgets.update_one({"user_id":user["id"],"month":month,"category_id":cat},{"$set":doc},upsert=True); return {k:doc[k] for k in ["id","amount_paise","category_id","month","created_at"]}
@router.get("/budgets/{budget_id}/status")
def budget_status(budget_id: int,user=Depends(get_current_user)):
    b=db.budgets.find_one({"id":budget_id,"user_id":user["id"]})
    if not b: raise HTTPException(404,"Budget not found")
    start=datetime.strptime(b["month"],"%Y-%m"); end=(start.replace(day=28)+timedelta(days=4)).replace(day=1)
    rows=user_transactions(user["id"],start,end); spent=sum(t["amount_paise"] for t in rows if t["transaction_type"]=="expense" and (b.get("category_id") is None or t["category_id"]==b["category_id"]))
    return {"budget_amount_paise":b["amount_paise"],"actual_spending_paise":spent,"remaining_paise":b["amount_paise"]-spent,"percentage_used":round(spent*100/b["amount_paise"],2),"is_overspent":spent>b["amount_paise"]}
@router.put("/budgets/{budget_id}")
def update_budget(budget_id:int,payload:dict,user=Depends(get_current_user)):
    b=db.budgets.find_one({"id":budget_id,"user_id":user["id"]});
    if not b: raise HTTPException(404,"Budget not found")
    db.budgets.update_one({"id":budget_id,"user_id":user["id"]},{"$set":{"amount_paise":int(payload.get("amount_paise",b["amount_paise"]))}}); return db.budgets.find_one({"id":budget_id,"user_id":user["id"]},{"_id":0,"user_id":0})
@router.delete("/budgets/{budget_id}")
def delete_budget(budget_id:int,user=Depends(get_current_user)):
    db.budgets.delete_one({"id":budget_id,"user_id":user["id"]}); return {"message":"Budget deleted"}

# ---------- Goals ----------
@router.get("/goals")
def goals(status_filter: Optional[str]=None,user=Depends(get_current_user)):
    q={"user_id":user["id"]};
    if status_filter:q["status"]=status_filter
    return [{k:v for k,v in g.items() if k!="_id" and k!="user_id"} for g in db.financial_goals.find(q).sort("created_at",-1)]
@router.post("/goals")
def create_goal(payload:dict,user=Depends(get_current_user)):
    doc={"id":next_id("financial_goals"),"user_id":user["id"],"name":payload.get("name","New goal"),"target_amount_paise":int(payload.get("target_amount_paise",0)),"current_savings_paise":int(payload.get("current_savings_paise",0)),"target_date":payload.get("target_date"),"monthly_contribution_paise":payload.get("monthly_contribution_paise"),"description":payload.get("description"),"status":"active","created_at":now()}
    db.financial_goals.insert_one(doc); return {k:v for k,v in doc.items() if k!="user_id"}
@router.get("/goals/{goal_id}")
def get_goal(goal_id:int,user=Depends(get_current_user)):
    g=db.financial_goals.find_one({"id":goal_id,"user_id":user["id"]},{"_id":0,"user_id":0});
    if not g:raise HTTPException(404,"Goal not found")
    return g
@router.put("/goals/{goal_id}")
def update_goal(goal_id:int,payload:dict,user=Depends(get_current_user)):
    allowed={k:v for k,v in payload.items() if k in ["name","target_amount_paise","current_savings_paise","target_date","monthly_contribution_paise","description","status"]}
    r=db.financial_goals.update_one({"id":goal_id,"user_id":user["id"]},{"$set":allowed});
    if not r.matched_count:raise HTTPException(404,"Goal not found")
    return db.financial_goals.find_one({"id":goal_id,"user_id":user["id"]},{"_id":0,"user_id":0})
@router.delete("/goals/{goal_id}")
def delete_goal(goal_id:int,user=Depends(get_current_user)):
    db.financial_goals.delete_one({"id":goal_id,"user_id":user["id"]});return {"message":"Goal deleted"}

# ---------- Statement import ----------
def process_statement_job(job_id, user_id, filename, raw):
    jobq={"job_id":job_id,"user_id":user_id}
    try:
        db.statement_jobs.update_one(jobq,{"$set":{"status":"processing","stage":"Reading statement","progress":10}})
        parsed, method = parse_statement(filename, raw)
        db.statement_jobs.update_one(jobq,{"$set":{"stage":"Normalising transactions","progress":55,"total_detected":len(parsed),"parser":method}})
        ensure_categories(user_id); inserted=0; duplicates=0
        for index, txn in enumerate(parsed):
            txn["user_id"]=user_id; txn["fingerprint"]=fingerprint(user_id,txn)
            cat=get_category(user_id,txn.pop("category_name"),txn["transaction_type"]); txn["category_id"]=cat["id"]
            txn.update({"id":next_id("transactions"),"created_at":now(),"updated_at":now(),"source":"statement_import"})
            try: db.transactions.insert_one(txn); inserted+=1
            except DuplicateKeyError: duplicates+=1
            if index % 20 == 0: db.statement_jobs.update_one(jobq,{"$set":{"stage":"Importing transactions","progress":55+int(40*(index+1)/max(len(parsed),1))}})
        db.statement_jobs.update_one(jobq,{"$set":{"status":"completed","stage":"Import completed","progress":100,"imported":inserted,"duplicates":duplicates,"failed":len(parsed)-inserted-duplicates,"completed_at":now()}})
        audit(user_id,"statement_import",{"filename":filename,"detected":len(parsed),"imported":inserted,"duplicates":duplicates})
    except Exception as exc:
        db.statement_jobs.update_one(jobq,{"$set":{"status":"failed","stage":"Import failed","error":str(exc)[:1000],"completed_at":now()}})
        audit(user_id,"statement_import_failed",{"filename":filename,"error":str(exc)[:500]})

def audit(user_id, tool_name, payload, status="success", actor="agent"):
    db.agent_tool_calls.insert_one({"id":next_id("agent_tool_calls"),"user_id":user_id,"tool_name":tool_name,"input":payload,"result":{},"status":status,"actor":actor,"created_at":now()})
@router.post("/statements/upload")
async def upload_statement(background_tasks:BackgroundTasks,file:UploadFile=File(...),user=Depends(get_current_user)):
    name=file.filename or "statement"; ext=name.lower().rsplit(".",1)[-1]
    if ext not in ["pdf","csv","xlsx","xlsm"]: raise HTTPException(400,"Upload PDF, CSV or Excel statement")
    max_bytes = get_settings().max_statement_size_mb * 1024 * 1024
    raw = await file.read(max_bytes + 1)
    if not raw or len(raw) > max_bytes:
        raise HTTPException(413, f"File is empty or exceeds {get_settings().max_statement_size_mb} MB")
    job_id=str(ObjectId()); doc={"job_id":job_id,"user_id":user["id"],"filename":name,"status":"queued","stage":"Queued for processing","progress":0,"created_at":now()}
    db.statement_jobs.insert_one(doc); background_tasks.add_task(process_statement_job,job_id,user["id"],name,raw)
    return {"job_id":job_id,"status":"queued","message":"Statement accepted for processing"}
@router.get("/statements/jobs/{job_id}")
def statement_job(job_id:str,user=Depends(get_current_user)):
    j=db.statement_jobs.find_one({"job_id":job_id,"user_id":user["id"]},{"_id":0})
    if not j:raise HTTPException(404,"Import job not found")
    return j
@router.get("/statements/history")
def statement_history(user=Depends(get_current_user)):
    return list(db.statement_jobs.find({"user_id":user["id"]},{"_id":0}).sort("created_at",-1).limit(30))

# ---------- AI and tool registry ----------
@router.get("/ai/settings")
def ai_settings(user=Depends(get_current_user)):
    s=db.ai_settings.find_one({"user_id":user["id"]}) or {}; return {"provider":s.get("provider","ollama"),"model":s.get("model",get_settings().ollama_model),"has_api_key":False}
@router.post("/ai/settings")
def update_ai_settings(payload:dict,user=Depends(get_current_user)):
    db.ai_settings.update_one({"user_id":user["id"]},{"$set":{"provider":payload.get("provider","ollama"),"model":payload.get("model",get_settings().ollama_model)}},upsert=True); return ai_settings(user)
@router.post("/ai/test-connection")
def test_ai(user=Depends(get_current_user)):
    import requests
    try:r=requests.get(get_settings().ollama_base_url.rstrip("/")+"/api/tags",timeout=5);r.raise_for_status();return {"success":True,"provider":"ollama","models":[m.get("name") for m in r.json().get("models",[])]}
    except Exception as exc:return {"success":False,"message":str(exc)}
@router.delete("/ai/settings/key")
def delete_ai_key(user=Depends(get_current_user)):return {"message":"No external AI key is stored in this MongoDB build."}
@router.get("/agent/tools")
def list_agent_tools(user=Depends(require_developer)):
    return [{"name":name,"description":meta["description"],"input_schema":meta["input_schema"],"risk":meta["risk"]} for name,meta in TOOL_REGISTRY.items()]
@router.get("/agent/calls")
def list_agent_calls(limit: int = Query(100, ge=1, le=500), user=Depends(require_developer)):
    return list(db.agent_tool_calls.find({}, {"_id":0}).sort("created_at",-1).limit(limit))
@router.get("/agent/overview")
def agent_overview(user=Depends(require_developer)):
    return {"registered_tools": len(TOOL_REGISTRY), "total_calls": db.agent_tool_calls.count_documents({}), "successful_calls": db.agent_tool_calls.count_documents({"status": "success"}), "failed_calls": db.agent_tool_calls.count_documents({"status": "failed"}), "total_runs": db.agent_runs.count_documents({}), "failed_runs": db.agent_runs.count_documents({"status": "failed"}), "latest_calls": list(db.agent_tool_calls.find({}, {"_id": 0}).sort("created_at", -1).limit(8))}
@router.post("/agent/execute")
def execute_agent_tool(payload:dict,user=Depends(require_developer)):
    name=payload.get("tool_name"); args=payload.get("arguments",{})
    if name not in TOOL_REGISTRY: raise HTTPException(404,"Unknown tool")
    try:
        result=execute_tool(name,args,user["id"],actor="developer_ui")
        return {"tool_name":name,"success":True,"result":result}
    except Exception as exc:
        raise HTTPException(400,str(exc))

@router.post("/ai/chat")
def ai_chat(payload: dict, user=Depends(get_current_user)):
    from app.services.agent_orchestrator import run_finance_agent
    message = str(payload.get("message", "")).strip()
    if not message:
        raise HTTPException(400, "Message is required")
    if len(message) > 1000:
        raise HTTPException(400, "Message must be 1000 characters or fewer")
    return run_finance_agent(message, user["id"])


@router.get("/agent/runs")
def list_agent_runs(limit: int = Query(50, ge=1, le=200), user=Depends(require_developer)):
    return list(db.agent_runs.find({}, {"_id": 0}).sort("created_at", -1).limit(limit))
