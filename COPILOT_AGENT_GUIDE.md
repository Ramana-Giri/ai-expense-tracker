# GitHub Copilot CLI — Finance Agent Setup

The finance agent is exposed to GitHub Copilot CLI as a local Model Context Protocol (MCP) server.

**Important separation:** the React/FastAPI application does not launch GitHub Copilot CLI as a child process. You run Copilot CLI in a developer terminal. It starts `backend/mcp_server.py` over stdio and can call the registered finance tools. This keeps user requests and developer agent access separated.

## Before starting

1. Configure MongoDB Atlas in `backend/.env`.
2. Set `DEVELOPER_EMAILS` to an email address allowed to use the developer role.
3. Set `FINANCE_MCP_DEVELOPER_EMAIL` to the same email address.
4. Register that email in the web app (or log in after adding the allow-list).
5. Confirm the account can use Developer Login and open `/developer`.
6. Create the backend virtual environment and install `backend/requirements.txt`.
7. Install and authenticate GitHub Copilot CLI using your GitHub account/subscription.

The MCP server loads `backend/.env`, checks that the configured email belongs to a MongoDB user with `role=developer`, and then exposes tools for that developer account.

## Workspace MCP configuration

The project root `.mcp.json` is configured for the Windows virtual environment created at `backend/.venv`. Start Copilot CLI from the repository root so it discovers the workspace `.mcp.json`.

```powershell
cd D:\Pilot\expense\ai-expense-tracker
copilot
```

On the first launch, approve/trust the workspace MCP configuration when Copilot CLI asks. Then use `/mcp` or `/mcp list` to verify the finance server is connected and its tools are visible.

If your virtual environment is stored elsewhere, edit `.mcp.json` to point `command` to the correct Python executable. For example, the Windows command path is `backend/.venv/Scripts/python.exe` when the config uses `cwd: backend`.

## Registered tools

| Tool | Purpose | Access |
|---|---|---|
| `finance_monthly_summary` | Current-month income, expenses and net cash flow | Read-only |
| `finance_search_transactions` | Search the configured developer's transactions | Read-only |
| `finance_detect_duplicates` | Find possible duplicate groups | Read-only |
| `finance_spending_by_category` | Current-month category totals | Read-only |
| `finance_suggest_categories` | Suggest categories for `Other` expenses; does not apply them | Read-only |
| `finance_tool_registry` | Describe available finance tools | Read-only |

Every tool call is persisted in `agent_tool_calls` with actor `github_copilot_cli`, input, result, status, timestamp and duration. Developer Console shows these calls.

## Useful Copilot prompts

- "Use the finance tool registry and summarize my current-month income and expenses."
- "Search my transactions for Swiggy and report the matching dates and amounts."
- "Find possible duplicate transactions from the last 90 days. Do not delete anything."
- "Show my current-month spending by category."
- "Suggest categories for transactions marked Other. Do not apply any changes."

## Troubleshooting

### Server does not appear

- Run Copilot CLI from the repository root.
- Confirm `.mcp.json` is valid JSON.
- Check the `cwd` and Python executable in `.mcp.json`.
- Run `copilot mcp list` or `/mcp list`.
- Confirm the workspace folder is trusted.

### MCP server reports developer account not found

- Confirm `backend/.env` has `FINANCE_MCP_DEVELOPER_EMAIL`.
- Confirm the same email is in `DEVELOPER_EMAILS`.
- Confirm that email has registered and its MongoDB user document has `role: developer`.
- Check MongoDB Atlas connectivity.

### Server process exits

From `backend`, activate `.venv` and run:

```powershell
python mcp_server.py
```

The process waits for MCP stdio messages; it is not a browser URL. Stop it with Ctrl+C after diagnosing.
