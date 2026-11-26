"""Local MCP server for GitHub Copilot CLI.
Only exposes the developer account selected by FINANCE_MCP_DEVELOPER_EMAIL.
All tool invocations are written to MongoDB agent_tool_calls.
"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except Exception:
    pass
from mcp.server.fastmcp import FastMCP
from app.database import get_db, next_id
from app.services.agent_tools import execute_tool, TOOL_REGISTRY

mcp = FastMCP("finance-agent")

def developer_user_id():
    email = os.getenv("FINANCE_MCP_DEVELOPER_EMAIL", "").strip().lower()
    if not email:
        raise RuntimeError("Set FINANCE_MCP_DEVELOPER_EMAIL in backend/.env to a developer account email")
    user = get_db().users.find_one({"email": email, "role": "developer"})
    if not user:
        raise RuntimeError("Developer account not found. Add its email to DEVELOPER_EMAILS, register/login once, then configure FINANCE_MCP_DEVELOPER_EMAIL.")
    return int(user["id"])

@mcp.tool()
def finance_monthly_summary() -> dict:
    """Read current-month recorded income, expenses and net cash flow for the configured developer account."""
    return execute_tool("get_monthly_summary", {}, developer_user_id(), actor="github_copilot_cli")

@mcp.tool()
def finance_search_transactions(query: str, limit: int = 20) -> dict:
    """Search the configured developer account's transaction descriptions and merchants."""
    return execute_tool("search_transactions", {"query": query, "limit": limit}, developer_user_id(), actor="github_copilot_cli")

@mcp.tool()
def finance_detect_duplicates(days: int = 90) -> dict:
    """Find possible duplicate transactions in the last N days. Read-only; does not delete anything."""
    return execute_tool("detect_duplicate_transactions", {"days": days}, developer_user_id(), actor="github_copilot_cli")

@mcp.tool()
def finance_spending_by_category() -> dict:
    """Get current-month expense totals grouped by category."""
    return execute_tool("analyse_spending_categories", {}, developer_user_id(), actor="github_copilot_cli")

@mcp.tool()
def finance_suggest_categories(limit: int = 50) -> dict:
    """Suggest categories for expense transactions currently classified as Other. Suggestions are not applied automatically."""
    return execute_tool("categorize_uncategorized_transactions", {"limit": limit}, developer_user_id(), actor="github_copilot_cli")

@mcp.tool()
def finance_tool_registry() -> dict:
    """Describe the finance tools available to this Copilot CLI session."""
    uid = developer_user_id()
    get_db().agent_tool_calls.insert_one({"id": next_id("agent_tool_calls"), "user_id": uid, "tool_name": "finance_tool_registry", "input": {}, "result": {"tool_count": len(TOOL_REGISTRY)}, "status": "success", "actor": "github_copilot_cli", "created_at": __import__("datetime").datetime.utcnow()})
    return {"tools": [{"name": n, **m} for n, m in TOOL_REGISTRY.items()], "developer_user_id": uid}

if __name__ == "__main__":
    mcp.run(transport="stdio")
