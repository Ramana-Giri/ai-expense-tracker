# AI Expense Tracker

A MongoDB-backed personal finance tracker with statement ingestion, an auditable deterministic agent workflow, and a developer-only GitHub Copilot CLI integration over MCP.

## Features

- User and developer login with server-enforced roles.
- MongoDB persistence for accounts, transactions, categories, budgets, goals, payment methods, statement imports and agent telemetry.
- Personal dashboard with income, expenses, net cash flow, trends and category breakdowns.
- Manual transaction management, budgets, goals and CSV export.
- Bank statement upload: CSV, XLSX, XLSM and PDF.
- PDF table/text extraction with `pdfplumber`; scanned PDF OCR fallback with `PyMuPDF`, Pillow, `pytesseract` and the Tesseract executable.
- Import pipeline with normalisation, category suggestions, stable per-user duplicate fingerprints and import audit.
- User-facing finance assistant that runs bounded read-only tools through a deterministic state machine.
- Developer console with tool registry, tool test bench, run history, call inputs/results, failures and timings.
- GitHub Copilot CLI MCP server. Copilot CLI is a separate developer agent process; the FastAPI server does not spawn a CLI process.

## Architecture

Read [ARCHITECTURE.md](ARCHITECTURE.md) and [COPILOT_AGENT_GUIDE.md](COPILOT_AGENT_GUIDE.md).

## Setup (Windows 11)

### 1. Configure MongoDB Atlas

1. Create a MongoDB Atlas database and database user.
2. Add the IP address of the machine running the backend to the Atlas network access list. For local development, avoid opening the cluster to the whole internet unless you understand the risk.
3. Copy `backend/.env.example` to `backend/.env`.
4. Set `MONGODB_URI` to your Atlas connection string and `MONGODB_DATABASE=ai_expense_tracker`.
5. Add the developer login email to `DEVELOPER_EMAILS`.
6. Set `FINANCE_MCP_DEVELOPER_EMAIL` to the same developer email.
7. Replace `SECRET_KEY` with a long random secret. Generate one with:
   `python -c "import secrets; print(secrets.token_urlsafe(48))"`

Keep `backend/.env` private. Never commit it or paste the MongoDB connection string into chat.

### 2. Backend

Open CMD or PowerShell:

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` before starting the server. If you already created `.env`, do not overwrite it with the example.

Start the API:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

The API checks MongoDB connectivity and creates indexes on startup. Verify:

- Health: http://127.0.0.1:8000/api/health
- API docs: http://127.0.0.1:8000/docs

A successful health response reports `"status": "ok"` and `"database": "connected"`.

### 3. Frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### 4. Tesseract OCR (for scanned PDFs)

Install the Tesseract OCR Windows executable separately. Confirm the command is available:

```powershell
tesseract --version
```

If it is not on PATH, set `TESSERACT_CMD` in `backend/.env`, for example:

```dotenv
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

The Python package `pytesseract` is only a wrapper; it does not install the Tesseract executable. Text-based PDFs do not need OCR. CSV and Excel generally provide the most reliable statement imports.

## Role setup

A new account is a normal `user` by default. Developer access is not selectable in the registration form. To enable it:

1. Add the exact email to `DEVELOPER_EMAILS` in `backend/.env`.
2. Register that email or log in again after changing the allow-list.
3. Choose **Developer Login** on the login page.
4. The developer console appears only for accounts whose server-side role is `developer`.

If a user changes their email allow-list status, the backend reconciles the role on the next login.

## Statement import notes

- Supported formats: PDF, CSV, XLSX and XLSM (20 MB default; configurable).
- For scanned PDFs, the OCR fallback is used when PDF text extraction returns too little text.
- Imported rows must contain a transaction date, a narration/description, and debit/credit or amount information.
- Amounts are stored as integer paise.
- Imports are scoped to the signed-in user and deduplicated with a fingerprint. Duplicate rows are skipped rather than overwritten.
- The parser preserves the narration extracted from the statement. It does not invent missing UPI remarks or expand bank-truncated descriptions.
- For a statement with ambiguous columns, export CSV/Excel from the bank portal where possible and inspect the preview/summary before relying on the totals.

## Tests and verification

From `backend`:

```powershell
python -m pytest -q
python -m compileall app
```

The parser tests cover debit/credit classification and fingerprint stability. A live MongoDB Atlas connection, a local Tesseract installation, the Copilot CLI process and frontend production build must be verified in your environment; these are not simulated by the parser tests.

## Security notes

- Keep MongoDB credentials and `SECRET_KEY` in `backend/.env`.
- Developer role is assigned only by the backend allow-list.
- Finance MCP tools are read-only.
- Each tool call records actor, arguments, result/status and duration in MongoDB. The developer console is intentionally privileged and can inspect this telemetry.
- Never expose the developer MCP server to the public internet; it is a local stdio process.


#### Frontend dependency/security notes
- Do not run `npm audit fix --force` blindly: it can install breaking major-version changes. Review `npm audit` and update affected packages deliberately.
- If npm reports that `esbuild` install scripts are pending approval, review and approve the package with `npm approve-scripts esbuild` when you trust the dependency, then restart Vite.
