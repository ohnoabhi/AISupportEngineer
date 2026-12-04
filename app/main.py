from fastapi import FastAPI, HTTPException, Response
from psycopg.errors import ForeignKeyViolation

from app.diagnosis import diagnose_ticket
from app.llm import MODEL, InvalidModelResponse, ModelUnavailable, diagnose_with_model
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
    return {"ticket_id": ticket_id, **diagnose_ticket(ticket)}


@app.get("/tickets/{ticket_id}/diagnosis/llm")
def get_model_diagnosis(ticket_id: str):
    ticket = get_ticket(ticket_id)
    try:
        diagnosis = diagnose_with_model(ticket)
    except ModelUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except InvalidModelResponse as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    return {"ticket_id": ticket_id, "model": MODEL, **diagnosis.model_dump()}
