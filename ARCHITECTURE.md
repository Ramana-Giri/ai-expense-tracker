# AI Expense Tracker — Architecture

## Runtime components

- **React + Vite**: normal finance dashboard for all users; developer console is rendered only for allow-listed developer accounts.
- **FastAPI**: authentication, transactions, dashboard aggregation, statement ingestion and role-protected developer telemetry.
- **MongoDB Atlas**: users, categories, transactions, budgets, financial goals, statement jobs, agent runs and tool-call audit records.
- **Statement ingestion pipeline**: CSV/Excel parsing, PDF text/table extraction with `pdfplumber`, scanned-PDF fallback using `PyMuPDF` + `pytesseract` + Tesseract OCR.
- **Agent orchestrator**: deterministic state machine for user-facing finance questions. It plans a bounded set of read-only tools, executes them, records each call and stores the run state.
- **GitHub Copilot CLI**: developer-side agent. Copilot CLI connects to `backend/mcp_server.py` over local stdio MCP. It is intentionally not launched by the public web API.

## Agent execution flow

1. User asks a question in the AI Assistant, or the developer asks Copilot CLI to inspect finance data.
2. The backend/MCP entry point validates the user or configured developer account.
3. The orchestrator selects a bounded plan from the registered tool catalogue.
4. Each tool executes against the caller's own MongoDB records (MCP uses the configured developer account).
5. Tool input, result, status, actor and duration are written to `agent_tool_calls`.
6. User-facing agent run state and step history are stored in `agent_runs`.
7. The developer console displays tool registry, calls, run history, failures and execution duration.

All registered finance tools are read-only. They do not delete, alter or automatically recategorise transactions. Category suggestions are proposals only.

## MongoDB collections

`users`, `counters`, `categories`, `transactions`, `budgets`, `financial_goals`, `payment_methods`, `statement_jobs`, `agent_tool_calls`, `agent_runs`, `ai_settings`.

Money is stored as integer paise. Statement imports are deduplicated using a stable fingerprint scoped to the user. The original narration is retained as extracted; the system does not invent missing UPI remarks or truncated details.

## Roles

- `user`: normal expense tracker, statements, budgets, goals and AI assistant.
- `developer`: same finance experience plus developer console and access to read-only agent telemetry.
- Developer role is assigned only when the account email is present in `DEVELOPER_EMAILS`. A client cannot promote itself by sending `role=developer`.

## Copilot CLI boundary

Copilot CLI is a separate developer process, not a service spawned by FastAPI. It connects through MCP and uses only the explicit tool allow-list in `.mcp.json`. The MCP server reads `FINANCE_MCP_DEVELOPER_EMAIL` from `backend/.env` and verifies that the matching MongoDB user has the developer role.
