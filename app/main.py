from fastapi import FastAPI, HTTPException, Response
from psycopg.errors import ForeignKeyViolation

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
