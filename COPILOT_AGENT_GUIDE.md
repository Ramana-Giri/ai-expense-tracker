# Finance Agent — GitHub Copilot CLI

This project exposes its finance data operations to GitHub Copilot CLI through the local MCP server configured in `.mcp.json`.

## Start the stack

1. Start MongoDB-backed FastAPI from `backend` with the `.venv` active.
2. Register and log in using an email included in `DEVELOPER_EMAILS`.
3. Set `FINANCE_MCP_DEVELOPER_EMAIL` to that same developer email in `backend/.env`.
4. From the repository root, start `copilot`. Trust the workspace when prompted so Copilot CLI loads `.mcp.json`.
5. Run `/mcp list` and verify `finance-agent` is connected.

## Suggested prompts

- "Use finance-agent tools to summarise my current month income and expenses. Cite the figures returned by the tool."
- "Search my transactions for Swiggy and show the most recent records. Do not alter any records."
- "Check for possible duplicate transactions over the last 60 days. Explain why each group may be a duplicate; do not delete anything."
- "Analyse current-month category totals and identify the largest categories. Use the actual tool output only."
- "Suggest categories for transactions currently classified as Other. Show the proposed mappings for review; do not apply changes."

## Safety contract

- Tools are scoped to the developer account named by `FINANCE_MCP_DEVELOPER_EMAIL` and require that account to have the `developer` role in MongoDB.
- All finance tool invocations are recorded in `agent_tool_calls` and shown in the web Developer Console.
- The currently exposed MCP tools are read-only. The category tool returns proposals only.
- Never ask Copilot to obtain or store UPI PINs, OTPs, bank passwords, or credentials.
- Never infer a transaction, merchant, balance or financial fact that is absent from tool output.
- No tool can initiate a payment, transfer money, delete a transaction or modify a bank account.

Copilot CLI is a separate developer-facing agent client. The normal user web dashboard does not execute a local Copilot CLI process.
