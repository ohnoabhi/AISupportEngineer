# AI Support Engineer

This local prototype helps a support engineer review synthetic tickets. It shows the complaint, payment records, logs, runbook excerpt, and a recommended next step. An engineer can save an approval, rejection, or escalation with a reason.

## Run locally

From the project root in PowerShell, run setup to start the existing project-local PostgreSQL instance, install Python dependencies, and apply the SQL migrations. Setup expects the PostgreSQL binaries and initialized data directory under `.local-postgres/`.

```powershell
& .\.venv\Scripts\python.exe .\scripts\setup.py
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

If the virtual environment is missing, run setup with `py -3 .\scripts\setup.py`.

Open [ticket 41 in the review screen](http://127.0.0.1:8000/review/?ticket=TKT-00041) or [the API docs](http://127.0.0.1:8000/docs). The screen's **Run Groq** button uses the hosted model. Set `GROQ_API_KEY` in the ignored project `.env` file or the API process environment. To use local Qwen through the API, start the project-local Ollama service with `qwen2.5:1.5b` available on port 11434 and select `provider=ollama`.

## How a review works

1. FastAPI fetches the ticket evidence from PostgreSQL. Runbook retrieval uses a payment rule or matches a log event against Markdown sections under `runbooks/`.
2. Groq or Ollama receives the evidence, excerpts, and system instructions. Python validates the response format and cited IDs. For the gateway timeout, duplicate capture, and overdue carrier scan patterns, Python supplies a record-based finding and checked action.
3. The review screen shows one **Recommended next step**. **Decision details** contains the model proposal, checked action, and reason for any change when available.
4. A saved investigation keeps the original diagnosis and can receive one engineer decision. The review records a judgment. The engineer performs any real-world follow-up separately.

## Smoke tests and handoff

Call `GET /tickets/{ticket_id}/diagnosis/llm?provider=groq` for these synthetic tickets. Check the evidence and action as well as `diagnosis_source`.

| Ticket | Expected result |
|---|---|
| `TKT-00042` | Groq recommends verifying the rejected refund and escalating before trying another refund. |
| `TKT-00040` | Python reports a pending payment and unknown outcome, then recommends reconciliation before retrying. |
| `TKT-00041` | Python recommends verifying handoff and the latest scan, with a trace conditional on the delivery window having passed. |
| `TKT-00050` | Python cites both captures and recommends reconciliation before an approved reversal. |

Latest smoke test passed all four cases, confirmed the updated dashboard assets are served, and read back the saved QA approval for ticket 41. Browser rendering and form submission still need a browser walkthrough. Gateway advice still omits the runbook's related-incident check.

For the next chat, start here. The prototype's ticket, diagnosis, saved investigation, and review flow is in place. The next useful improvement is to turn the cases above into a repeatable regression test and check which runbook steps each recommendation preserves.
