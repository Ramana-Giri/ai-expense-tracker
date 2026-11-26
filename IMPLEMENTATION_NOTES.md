# Implementation notes

## Main corrections

- Removed the unused SQLAlchemy/SQLite route modules and old ORM model files. The active FastAPI application now mounts the MongoDB API router only.
- Standardised configuration with Pydantic Settings `extra="ignore"` and an absolute `backend/.env` path. All supported MongoDB, developer allow-list, Copilot MCP, Ollama and OCR settings are declared.
- Added MongoDB indexes for user-scoped transactions, categories, budgets, payment methods, statement jobs and agent telemetry.
- Moved custom payment methods from browser `localStorage` into a user-scoped MongoDB collection.
- Fixed duplicate transaction submission between the transaction modal and its parent page.
- Fixed local-date handling for manually entered transactions.
- Fixed PDF table extraction so table boundaries are preserved, and added CSV CP1252 fallback plus additional bank header aliases.
- Added bounded statement upload reads and a configurable file-size limit.
- Added deterministic agent run state tracking, registered read-only tools, tool argument validation, audit logging and developer run inspection.
- Added the GitHub Copilot CLI stdio MCP server and a workspace `.mcp.json` definition.
- Replaced placeholder AI Assistant and API-key settings screens with working finance assistant and Ollama connection settings.
- Fixed CSV export to download the API-generated export.

## Validation performed here

- Backend Python compilation: passed.
- Backend automated tests: 12 passed.
- Frontend JS/JSX syntax transpilation: passed.
- `.mcp.json` JSON parsing: passed.

## Not verified in this build environment

- Live MongoDB Atlas connection and index creation (requires your Atlas URI and network access).
- Actual Tesseract OCR of a scanned statement (requires the Tesseract Windows executable installed).
- Live GitHub Copilot CLI MCP handshake (requires Copilot CLI installed, authenticated and workspace trusted).
- Vite production build (the dependency installation attempt timed out in this environment; frontend source syntax was checked separately).

The app does not drop or reset MongoDB collections. It creates indexes and writes records to the configured database. Existing data is not automatically copied from any separate SQLite file; this ZIP contains no source SQLite database to migrate.
