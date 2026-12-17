# AI Support Engineer

This completed learning prototype helps a support engineer review synthetic tickets. It shows the complaint, payment records, logs, runbook excerpt, and a recommended next step. An engineer can save an approval, rejection, or escalation with a reason.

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
2. Python checks for verified patterns. A verified authorization hold produces a finding, citations, and a recommendation with zero model calls. For a gateway timeout, duplicate capture, or overdue carrier scan, Python supplies the recommendation and the app requests a model proposal for comparison.
3. For other tickets, Groq or Ollama drafts a diagnosis. Python validates the response format and cited IDs. If the model classifies a ticket with no linked order as a delivery issue, Python asks for the order ID. An invalid diagnosis falls back to manual review when Python has no verified finding.
4. The review screen shows one **Recommended next step**. **Decision details** shows the model proposal and the checked action when available. Each saved investigation can receive one engineer decision.

## Demo tickets

Open a ticket and click **Run Groq**. The diagnosis can also be checked with `GET /tickets/{ticket_id}/diagnosis/llm?provider=groq`.

| Ticket | Expected result |
|---|---|
| [41 · Overdue carrier scan](http://127.0.0.1:8000/review/?ticket=TKT-00041) | Python recommends checking handoff and the latest scan. Open a trace only if the delivery window has passed. |
| [49 · Refund pending](http://127.0.0.1:8000/review/?ticket=TKT-00049) | Groq recommends checking settlement and escalating if the processing window has passed. |
| [50 · Duplicate capture](http://127.0.0.1:8000/review/?ticket=TKT-00050) | Python cites both captures and recommends reconciliation before an approved reversal. |

## Verification and limitations

Five handler scenarios passed with synthetic evidence and stubbed model responses. The verified authorization hold kept its recommendation and citations with zero model calls. Removing the pending-release log sent the ticket through the model path.

One live API evaluation used eight selected synthetic tickets (40, 41, 42, 43, 46, 47, 49, and 50) and included both Python and Groq `openai/gpt-oss-120b` recommendations. All eight identified the main issue, cited relevant records or runbooks, and suggested a reasonable next step. Six findings stayed within the evidence, and five recommendations included the applicable runbook steps and conditions.

- Ticket 42 overstated a rejected refund request as a final refund denial. Ticket 43 inferred an incomplete order from missing fulfillment logs. The final outcomes were unknown in both cases.
- Ticket 40 omitted the related gateway incident check. Tickets 46 and 47 omitted the instruction to avoid another charge.

The review page and ticket API responded locally. The final verification covered API responses. Browser rendering and form submission remain unverified.
