"""Deterministic finance-agent orchestration.

The backend owns safe, predictable workflow execution. GitHub Copilot CLI is
the developer-facing agent and reaches the same read-only tools through MCP.
No browser automation or shell commands are exposed as finance tools.
"""
from datetime import datetime, timezone
from uuid import uuid4

from app.database import get_db
from app.services.agent_tools import execute_tool

db = get_db()

def _intent(message: str):
    text = message.lower()
    if any(word in text for word in ("duplicate", "repeated", "same transaction")):
        return "duplicates", [("detect_duplicate_transactions", {"days": 90})]
    if any(word in text for word in ("category", "categories", "where did i spend", "breakdown")):
        return "category_analysis", [("analyse_spending_categories", {})]
    if any(word in text for word in ("find", "search", "merchant", "transaction for")):
        # Keep the query deterministic and bounded; the search tool escapes regex.
        query = message.strip()
        for prefix in ("find ", "search ", "show "):
            if query.lower().startswith(prefix):
                query = query[len(prefix):]
                break
        if query.lower().startswith("for "):
            query = query[4:]
        for suffix in (" transactions", " transaction", " payments"):
            if query.lower().endswith(suffix):
                query = query[:-len(suffix)]
                break
        query = query.strip(" .?!")
        return "transaction_search", [("search_transactions", {"query": query[:100], "limit": 20})]
    return "monthly_summary", [
        ("get_monthly_summary", {}),
        ("analyse_spending_categories", {}),
    ]


def run_finance_agent(message: str, user_id: int):
    run_id = str(uuid4())
    created = datetime.now(timezone.utc).replace(tzinfo=None)
    run_doc = {
        "run_id": run_id,
        "user_id": user_id,
        "actor": "user_agent",
        "input": {"message": message[:1000]},
        "intent": None,
        "status": "received",
        "state_history": [{"state": "received", "at": created}],
        "steps": [],
        "created_at": created,
        "updated_at": created,
    }
    db.agent_runs.insert_one(run_doc)
    steps = []
    try:
        intent, plan = _intent(message)
        run_doc["intent"] = intent
        run_doc["status"] = "planned"
        run_doc["state_history"].append({"state": "planned", "at": datetime.utcnow(), "plan": [x[0] for x in plan]})
        db.agent_runs.update_one({"run_id": run_id}, {"$set": {"intent": intent, "status": "planned", "state_history": run_doc["state_history"]}})
        run_doc["status"] = "executing"
        run_doc["state_history"].append({"state": "executing", "at": datetime.utcnow()})
        db.agent_runs.update_one({"run_id": run_id}, {"$set": {"status": "executing", "state_history": run_doc["state_history"]}})

        results = {}
        for tool_name, arguments in plan:
            output = execute_tool(tool_name, arguments, user_id, actor="user_agent")
            results[tool_name] = output
            steps.append({
                "step": tool_name.replace("_", " ").title(),
                "status": "completed",
                "tool_call": {"tool_name": tool_name, "parameters": arguments},
                "tool_result": {"tool_name": tool_name, "result": output, "success": True},
            })
        response = _render_response(intent, results)
        finished = datetime.utcnow()
        history = run_doc["state_history"] + [{"state": "completed", "at": finished}]
        db.agent_runs.update_one(
            {"run_id": run_id},
            {"$set": {"status": "completed", "steps": steps, "response": response, "updated_at": finished, "state_history": history}},
        )
        return {"run_id": run_id, "response": response, "execution_steps": steps, "error": None}
    except Exception as exc:
        failed = datetime.utcnow()
        run_doc["state_history"].append({"state": "failed", "at": failed, "reason": str(exc)[:500]})
        db.agent_runs.update_one(
            {"run_id": run_id},
            {"$set": {"status": "failed", "updated_at": failed, "state_history": run_doc["state_history"], "steps": steps, "error": str(exc)[:500]}},
        )
        return {"run_id": run_id, "response": "I couldn't complete that analysis. Please try again.", "execution_steps": steps, "error": str(exc)[:500]}


def _render_response(intent, results):
    if intent == "monthly_summary":
        summary = results["get_monthly_summary"]
        income = summary["income_paise"] / 100
        expense = summary["expense_paise"] / 100
        net = summary["net_paise"] / 100
        categories = results["analyse_spending_categories"].get("categories", [])
        category_text = ", ".join(f'{x["category"]}: ₹{x["amount_paise"]/100:,.2f}' for x in categories[:5])
        extra = f" Top expense categories: {category_text}." if category_text else " No expense categories are recorded for this month yet."
        return f'This month, recorded income is ₹{income:,.2f}, expenses are ₹{expense:,.2f}, and net cash flow is ₹{net:,.2f}.{extra}'
    if intent == "category_analysis":
        rows = results["analyse_spending_categories"].get("categories", [])
        if not rows:
            return "There are no recorded expenses for the current month yet."
        return "Your current-month spending by category: " + "; ".join(f'{x["category"]}: ₹{x["amount_paise"]/100:,.2f}' for x in rows[:10]) + "."
    if intent == "duplicates":
        groups = results["detect_duplicate_transactions"].get("possible_duplicates", [])
        if not groups:
            return "I didn't find any possible duplicate groups in the last 90 days."
        examples = []
        for group in groups[:5]:
            key = group.get("_id", {})
            examples.append(
                f'{key.get("date", "Unknown date")} · {key.get("description", "Unknown narration")} · '
                f'₹{key.get("amount", 0)/100:,.2f} · {group.get("count", 0)} occurrences'
            )
        return f"I found {len(groups)} possible duplicate group(s) in the last 90 days. " + "; ".join(examples) + ". These are candidates for review; nothing was deleted."
    rows = results["search_transactions"].get("transactions", [])
    if not rows:
        return "I couldn't find matching transactions in your recorded data."
    examples = []
    for row in rows[:5]:
        date_value = row.get("transaction_date", "")
        if isinstance(date_value, str):
            date_value = date_value[:10]
        examples.append(
            f'{date_value} · {row.get("description", "Unknown narration")} · '
            f'₹{row.get("amount_paise", 0)/100:,.2f} ({row.get("transaction_type", "transaction")})'
        )
    return f"I found {len(rows)} matching transaction(s): " + "; ".join(examples) + "."
