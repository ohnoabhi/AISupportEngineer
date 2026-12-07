from fastapi import FastAPI, HTTPException, Response
from psycopg.errors import ForeignKeyViolation

from app.diagnosis import captured_payment_facts, diagnose_ticket
from app.llm import MODELS, InvalidModelResponse, ModelUnavailable, Provider, diagnose_with_model
from app.runbooks import get_runbook
from app.schemas import TicketCreate, TicketUpdate
from app.tickets import create_ticket, list_recent_tickets, lookup_ticket, update_ticket


app = FastAPI(title="AI Support Engineer")


@app.get("/tickets")
def get_tickets():
    return list_recent_tickets()


@app.post("/tickets", status_code=201)
def post_ticket(payload: TicketCreate, response: Response):
    try:
        ticket = create_ticket(payload)
    except ForeignKeyViolation as error:
        raise HTTPException(
            status_code=422,
            detail="The customer must exist, and any supplied order must belong to that customer.",
        ) from error
    response.headers["Location"] = f"/tickets/{ticket['ticket_id']}"
    return ticket


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str):
    ticket = lookup_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} was not found.")
    return ticket


@app.patch("/tickets/{ticket_id}")
def patch_ticket(ticket_id: str, payload: TicketUpdate):
    ticket = update_ticket(ticket_id, payload)
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} was not found.")
    return ticket


@app.get("/tickets/{ticket_id}/diagnosis")
def get_ticket_diagnosis(ticket_id: str):
    ticket = get_ticket(ticket_id)
    diagnosis = diagnose_ticket(ticket)
    runbook = get_runbook(diagnosis["category"], ticket["logs"])
    return {"ticket_id": ticket_id, **diagnosis, "runbook": runbook}


@app.get("/tickets/{ticket_id}/diagnosis/llm")
def get_model_diagnosis(ticket_id: str, provider: Provider = "ollama"):
    ticket = get_ticket(ticket_id)
    payment_facts = captured_payment_facts(ticket["payments"])
    runbook = get_runbook(diagnose_ticket(ticket)["category"], ticket["logs"])
    try:
        diagnosis = diagnose_with_model(ticket, payment_facts, provider, runbook=runbook)
    except ModelUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except InvalidModelResponse as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    return {
        "ticket_id": ticket_id,
        "provider": provider,
        "model": MODELS[provider],
        "verified_payment_facts": payment_facts,
        "runbook": runbook,
        **diagnosis.model_dump(),
    }
