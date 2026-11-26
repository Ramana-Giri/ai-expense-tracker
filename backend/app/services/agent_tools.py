"""Read-only finance tool registry shared by the web agent and Copilot MCP."""
import re
from datetime import date, datetime, timedelta

from app.database import get_db, next_id
from app.services.statement_parser import classify
from app.services.tool_validation import validate_arguments

db = get_db()

TOOL_REGISTRY = {
    "get_monthly_summary": {
        "description": "Get the current-month income, expenses and net cash flow.",
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
        "risk": "read",
    },
    "search_transactions": {
        "description": "Search the user's transactions by description or merchant.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "minLength": 1, "maxLength": 100},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        "risk": "read",
    },
    "detect_duplicate_transactions": {
        "description": "Find possible repeated transactions; never deletes anything.",
        "input_schema": {
            "type": "object",
            "properties": {"days": {"type": "integer", "minimum": 1, "maximum": 365}},
            "additionalProperties": False,
        },
        "risk": "read",
    },
    "analyse_spending_categories": {
        "description": "Calculate current-month expense totals grouped by category.",
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
        "risk": "read",
    },
    "categorize_uncategorized_transactions": {
        "description": "Suggest categories for Other expenses without applying changes.",
        "input_schema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100}},
            "additionalProperties": False,
        },
        "risk": "read",
    },
    "finance_tool_registry": {
        "description": "Describe the registered read-only finance tools available to the agent.",
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
        "risk": "read",
    },
}


def json_safe(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, list):
        return [json_safe(item) for item in value]
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    return value


def execute_tool(name, args, user_id, actor="copilot_mcp"):
    started = datetime.utcnow()
    status = "success"
    error_message = None
    result = {}
    try:
        if name not in TOOL_REGISTRY:
            raise ValueError("Tool not found")
        args = validate_arguments(TOOL_REGISTRY[name]["input_schema"], args)

        if name == "get_monthly_summary":
            start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            rows = list(db.transactions.find({"user_id": user_id, "transaction_date": {"$gte": start}}))
            income = sum(row["amount_paise"] for row in rows if row["transaction_type"] == "income")
            expense = sum(row["amount_paise"] for row in rows if row["transaction_type"] == "expense")
            result = {
                "period": start.strftime("%Y-%m"),
                "income_paise": income,
                "expense_paise": expense,
                "net_paise": income - expense,
                "transaction_count": len(rows),
            }
        elif name == "search_transactions":
            query = re.escape(args["query"].strip())
            limit = args.get("limit", 20)
            rows = list(db.transactions.find(
                {
                    "user_id": user_id,
                    "$or": [
                        {"description": {"$regex": query, "$options": "i"}},
                        {"merchant": {"$regex": query, "$options": "i"}},
                    ],
                },
                {"_id": 0, "fingerprint": 0},
            ).sort("transaction_date", -1).limit(limit))
            result = {"count": len(rows), "transactions": json_safe(rows)}
        elif name == "detect_duplicate_transactions":
            days = args.get("days", 90)
            since = datetime.utcnow() - timedelta(days=days)
            pipeline = [
                {"$match": {"user_id": user_id, "transaction_date": {"$gte": since}}},
                {"$group": {
                    "_id": {
                        "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$transaction_date"}},
                        "amount": "$amount_paise",
                        "description": "$description",
                        "type": "$transaction_type",
                    },
                    "count": {"$sum": 1},
                    "ids": {"$push": "$id"},
                }},
                {"$match": {"count": {"$gt": 1}}},
                {"$limit": 100},
            ]
            result = {"possible_duplicates": list(db.transactions.aggregate(pipeline))}
        elif name == "analyse_spending_categories":
            start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            rows = list(db.transactions.find({
                "user_id": user_id,
                "transaction_type": "expense",
                "transaction_date": {"$gte": start},
            }))
            totals = {}
            for row in rows:
                category = db.categories.find_one({"user_id": user_id, "id": row["category_id"]})
                label = category["name"] if category else "Other"
                totals[label] = totals.get(label, 0) + row["amount_paise"]
            result = {"categories": [
                {"category": label, "amount_paise": amount}
                for label, amount in sorted(totals.items(), key=lambda item: item[1], reverse=True)
            ]}
        elif name == "finance_tool_registry":
            result = {
                "tools": [
                    {"name": tool_name, **metadata}
                    for tool_name, metadata in TOOL_REGISTRY.items()
                ]
            }
        elif name == "categorize_uncategorized_transactions":
            limit = args.get("limit", 50)
            other = db.categories.find_one({"user_id": user_id, "name": "Other", "transaction_type": "expense"})
            rows = list(db.transactions.find(
                {"user_id": user_id, "category_id": other["id"] if other else -1, "transaction_type": "expense"},
                {"_id": 0},
            ).limit(limit))
            result = {"proposals": [
                {
                    "transaction_id": row["id"],
                    "description": row["description"],
                    "suggested_category": classify(row["description"], "expense"),
                }
                for row in rows
            ]}
    except Exception as exc:
        status = "failed"
        error_message = str(exc)[:1000]
        raise
    finally:
        db.agent_tool_calls.insert_one({
            "id": next_id("agent_tool_calls"),
            "user_id": user_id,
            "tool_name": name,
            "input": args if isinstance(args, dict) else {},
            "result": result if status == "success" else {},
            "error": error_message,
            "status": status,
            "actor": actor,
            "duration_ms": int((datetime.utcnow() - started).total_seconds() * 1000),
            "created_at": datetime.utcnow(),
        })
    return result
