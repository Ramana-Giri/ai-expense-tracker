from datetime import datetime, timedelta
from app.database import get_db, next_id
from app.services.statement_parser import classify
from app.config import get_settings

db=get_db()
TOOL_REGISTRY={
 "get_monthly_summary":{"description":"Get the authenticated user's current-month income, expenses and net cash flow.","input_schema":{"type":"object","properties":{},"additionalProperties":False},"risk":"read"},
 "search_transactions":{"description":"Search the authenticated user's transactions by description or merchant.","input_schema":{"type":"object","properties":{"query":{"type":"string"},"limit":{"type":"integer","minimum":1,"maximum":50}},"required":["query"],"additionalProperties":False},"risk":"read"},
 "detect_duplicate_transactions":{"description":"Find repeated transactions with identical amount, date and description fingerprints.","input_schema":{"type":"object","properties":{"days":{"type":"integer","minimum":1,"maximum":365}},"additionalProperties":False},"risk":"read"},
 "analyse_spending_categories":{"description":"Calculate current-month expense totals grouped by category.","input_schema":{"type":"object","properties":{},"additionalProperties":False},"risk":"read"},
 "categorize_uncategorized_transactions":{"description":"Suggest categories for transactions currently assigned to Other. This tool only proposes changes; it does not alter transactions.","input_schema":{"type":"object","properties":{"limit":{"type":"integer","minimum":1,"maximum":100}},"additionalProperties":False},"risk":"read"}
}

def execute_tool(name,args,user_id,actor="copilot_mcp"):
    started=datetime.utcnow(); status="success"; error_message=None; result={}
    try:
        if name=="get_monthly_summary":
            start=datetime.utcnow().replace(day=1,hour=0,minute=0,second=0,microsecond=0); rows=list(db.transactions.find({"user_id":user_id,"transaction_date":{"$gte":start}}))
            income=sum(x["amount_paise"] for x in rows if x["transaction_type"]=="income"); expense=sum(x["amount_paise"] for x in rows if x["transaction_type"]=="expense")
            result={"period":start.strftime("%Y-%m"),"income_paise":income,"expense_paise":expense,"net_paise":income-expense,"transaction_count":len(rows)}
        elif name=="search_transactions":
            q=str(args.get("query","")); limit=max(1,min(int(args.get("limit",20)),50)); rows=list(db.transactions.find({"user_id":user_id,"$or":[{"description":{"$regex":q,"$options":"i"}},{"merchant":{"$regex":q,"$options":"i"}}]},{"_id":0,"fingerprint":0}).sort("transaction_date",-1).limit(limit)); result={"count":len(rows),"transactions":rows}
        elif name=="detect_duplicate_transactions":
            days=max(1,min(int(args.get("days",90)),365)); since=datetime.utcnow()-timedelta(days=days); pipeline=[{"$match":{"user_id":user_id,"transaction_date":{"$gte":since}}},{"$group":{"_id":{"date":{"$dateToString":{"format":"%Y-%m-%d","date":"$transaction_date"}},"amount":"$amount_paise","description":"$description","type":"$transaction_type"},"count":{"$sum":1},"ids":{"$push":"$id"}}},{"$match":{"count":{"$gt":1}}},{"$limit":100}]; result={"possible_duplicates":list(db.transactions.aggregate(pipeline))}
        elif name=="analyse_spending_categories":
            start=datetime.utcnow().replace(day=1,hour=0,minute=0,second=0,microsecond=0); rows=list(db.transactions.find({"user_id":user_id,"transaction_type":"expense","transaction_date":{"$gte":start}})); totals={}
            for x in rows:
                c=db.categories.find_one({"user_id":user_id,"id":x["category_id"]}); key=c["name"] if c else "Other"; totals[key]=totals.get(key,0)+x["amount_paise"]
            result={"categories":[{"category":k,"amount_paise":v} for k,v in sorted(totals.items(),key=lambda i:i[1],reverse=True)]}
        elif name=="categorize_uncategorized_transactions":
            limit=max(1,min(int(args.get("limit",50)),100)); other=db.categories.find_one({"user_id":user_id,"name":"Other","transaction_type":"expense"}); rows=list(db.transactions.find({"user_id":user_id,"category_id":other["id"] if other else -1,"transaction_type":"expense"},{"_id":0}).limit(limit)); result={"proposals":[{"transaction_id":x["id"],"description":x["description"],"suggested_category":classify(x["description"],"expense")} for x in rows]}
        else: raise ValueError("Tool not found")
    except Exception as exc:
        status="failed"; error_message=str(exc)[:1000]; raise
    finally:
        db.agent_tool_calls.insert_one({"id":next_id("agent_tool_calls"),"user_id":user_id,"tool_name":name,"input":args,"result":result if status=="success" else {},"error":error_message,"status":status,"actor":actor,"duration_ms":int((datetime.utcnow()-started).total_seconds()*1000),"created_at":datetime.utcnow()})
    return result
