# AI Expense Tracker — MongoDB + Statement Intelligence + Copilot CLI MCP

This revision migrates the active API from SQLAlchemy/SQLite to MongoDB and adds statement ingestion, OCR fallback, role-separated interfaces, developer telemetry and a local MCP server for GitHub Copilot CLI.

## Architecture

- **React user experience:** dashboard, transactions, budgets, goals, statement import and AI assistant. Regular users do not see developer telemetry.
- **FastAPI backend:** JWT auth, user-scoped MongoDB operations, statement import jobs and deterministic finance tools.
- **MongoDB Atlas:** users, categories, transactions, budgets, goals, statement jobs and agent tool audit records.
- **Statement processing:** CSV and Excel readers; PDF text/table extraction with pdfplumber; scanned PDF OCR fallback with PyMuPDF + Tesseract. Duplicate imports are skipped using a per-user transaction fingerprint.
- **Developer console:** tool registry, tool execution, success/failure, actor, duration and audit history. Developer accounts are allow-listed by email in `DEVELOPER_EMAILS`; users cannot self-select developer access.
- **GitHub Copilot CLI:** `.mcp.json` registers the local `finance-agent` MCP server. The server exposes read-only finance tools scoped to one configured developer account.

## Windows setup

### 1. MongoDB Atlas

Create an Atlas database user and allow-list only the IP address(es) you need. Copy `backend/.env.example` to `backend/.env` and set `MONGODB_URI`, `MONGODB_DATABASE`, `SECRET_KEY`, `DEVELOPER_EMAILS`, and `FINANCE_MCP_DEVELOPER_EMAIL`. Do not commit `.env` or share the URI.

Add the developer email to `DEVELOPER_EMAILS` **before** registering that email in the app. If it was already registered, restart the backend and log in again after adding the allow-list entry; login promotes that allow-listed account to developer. New registrations not on the allow-list are regular users.

### 2. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Check `http://localhost:8000/api/health` and `http://localhost:8000/docs`.

### 3. Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 4. Tesseract OCR (scanned PDFs only)

Install Tesseract OCR for Windows. The importer checks `TESSERACT_CMD`, PATH, and common Windows installation paths. Text-based PDFs, CSV and Excel files do not need Tesseract. If OCR is unavailable, the import job reports the actual error rather than silently guessing.

## Statement import

Navigate to **Import Statement** and upload a PDF, CSV or XLSX/XLSM file (max 20 MB). The backend creates a job and the page polls its status. It displays the processing stage, progress, detected rows, imported transactions and duplicates skipped. The dashboard reads the imported transactions immediately.

For best accuracy use your bank's CSV or Excel export. PDF extraction attempts text and table parsing first, then OCR for image-based PDFs. PDF statement layouts vary; if a PDF's transaction rows cannot be identified reliably, the importer fails with a useful message and recommends CSV/Excel rather than inventing rows. Review imported transactions after import.

Amounts are stored as integer paise. The parser recognises common Date/Transaction Date/Value Date, Description/Narration/Particulars, Debit/Withdrawal, Credit/Deposit and Amount columns.

## User and developer roles

- **User:** sees normal dashboard, transactions, budgets, goals, accounts/settings, AI assistant and statement import.
- **Developer:** sees the same tracker plus **Developer Console**, with tool registry and audit calls.
- Role assignment is controlled by the backend email allow-list. There is no role selector on public registration.

## GitHub Copilot CLI MCP setup

The repository contains `.mcp.json` for the Copilot CLI local MCP server. It loads `backend/.env` and binds to the developer account named in `FINANCE_MCP_DEVELOPER_EMAIL`. Register that developer account in the app first.

From the repository root, ensure `python` resolves to the backend virtual environment (or change `.mcp.json` command to the full path to `backend\.venv\Scripts\python.exe`). Then run (the included `.mcp.json` launches the backend virtual-environment Python on Windows):

```powershell
copilot mcp list
copilot
```

In Copilot CLI, use `/mcp list` to confirm `finance-agent` is connected. The MCP server exposes these read-only tools:

- `finance_monthly_summary`
- `finance_search_transactions`
- `finance_detect_duplicates`
- `finance_spending_by_category`
- `finance_suggest_categories` (suggestions only; does not update data)
- `finance_tool_registry`

Each invocation is written to `agent_tool_calls` and appears in the Developer Console. Copilot CLI is a separate developer-facing agent client; the web app does not shell out to a local Copilot CLI process. This keeps user requests and developer tooling separate.

## MongoDB collections

`users`, `counters`, `categories`, `transactions`, `budgets`, `financial_goals`, `ai_settings`, `statement_jobs`, and `agent_tool_calls`. Transaction queries are scoped by authenticated user ID. Developer telemetry is privileged and visible only to developer accounts.

## Security and limitations

- Never store UPI PINs, OTPs or bank passwords.
- Keep Atlas credentials in `.env`, not source control.
- Allow-list developer emails on the server; public registration cannot request developer role.
- Statement parsing is best-effort across bank-specific layouts. Validate statement imports and correct categories where necessary.
- The current Copilot MCP tools are read-only. Category suggestions are not automatically applied. No payment or money-transfer operation is exposed.
- OCR requires a separate Tesseract installation.
- Existing SQLite data is not automatically migrated; export it from the old app before switching if you need historical records.
