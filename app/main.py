from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from psycopg.errors import ForeignKeyViolation, UniqueViolation

from app.diagnosis import captured_payment_facts, diagnose_ticket, verified_diagnosis
from app.investigations import list_ticket_investigations, lookup_investigation, save_investigation, save_review
from app.llm import MODELS, InvalidModelResponse, ModelUnavailable, Provider, diagnose_with_model
from app.runbooks import get_runbook
from app.schemas import InvestigationReview, TicketCreate, TicketUpdate
from app.tickets import create_ticket, list_recent_tickets, lookup_ticket, update_ticket


app = FastAPI(title="AI Support Engineer")
app.mount("/review", StaticFiles(directory=Path(__file__).resolve().parent / "review", html=True), name="review")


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


def generate_model_diagnosis(ticket_id: str, provider: Provider):
    ticket = get_ticket(ticket_id)
    payment_facts = captured_payment_facts(ticket["payments"])
    ticket_diagnosis = diagnose_ticket(ticket)
    runbook = get_runbook(ticket_diagnosis["category"], ticket["logs"])
    verified = verified_diagnosis(ticket, payment_facts, runbook, ticket_diagnosis)
    action_kind = None
    if verified is not None:
        action_kind = {
            "verify_carrier_handoff": "carrier",
            "reconcile_gateway_payment": "payment",
            "review_duplicate_reversal": "payment",
        }.get(verified["action"])

    diagnosis = None
    if verified is None or action_kind is not None:
        try:
            diagnosis = diagnose_with_model(ticket, payment_facts, provider, runbook=runbook, action_kind=action_kind)
        except ModelUnavailable as error:
            if verified is None:
                raise HTTPException(status_code=503, detail=str(error)) from error
        except InvalidModelResponse:
            pass

    source = "python"
    if verified is not None:
        result = verified
        if action_kind is not None:
            result["proposed_action"] = diagnosis.action if diagnosis is not None else None
        if action_kind is not None and diagnosis is not None and diagnosis.action != result["action"]:
            result["action_check"] = {
                "open_carrier_trace": "The available records do not establish that the delivery window has passed.",
                "review_duplicate_reversal": "The payment is pending and no capture was recorded.",
                "reconcile_gateway_payment": "The records show multiple captures and support duplicate-reversal review after verification.",
            }[diagnosis.action]
    elif diagnosis is None:
        result = {
            "status": "insufficient_evidence",
            "finding": "The model did not return a valid diagnosis.",
            "evidence_ids": [],
            "next_action": "Review the ticket before responding.",
        }
    else:
        result = diagnosis.model_dump()
        if ticket["order_id"] is None and result.get("category") == "delivery":
            result["next_action"] = "Ask the customer for their order ID so we can check the delivery status."
        else:
            source = "model"
    return {
        "ticket_id": ticket_id,
        "provider": provider,
        "model": MODELS[provider] if diagnosis is not None else None,
        "diagnosis_source": source,
        "verified_payment_facts": payment_facts,
        "runbook": runbook,
        **result,
    }


@app.get("/tickets/{ticket_id}/diagnosis/llm")
def get_model_diagnosis(ticket_id: str, provider: Provider = "ollama"):
    return generate_model_diagnosis(ticket_id, provider)


@app.post("/tickets/{ticket_id}/investigations", status_code=201)
def post_investigation(ticket_id: str, response: Response, provider: Provider = "ollama"):
    diagnosis = generate_model_diagnosis(ticket_id, provider)
    investigation = save_investigation(ticket_id, diagnosis)
    response.headers["Location"] = f"/investigations/{investigation['investigation_id']}"
    return investigation


@app.get("/tickets/{ticket_id}/investigations")
def get_ticket_investigations(ticket_id: str):
    get_ticket(ticket_id)
    return list_ticket_investigations(ticket_id)


@app.get("/investigations/{investigation_id}")
def get_investigation(investigation_id: UUID):
    investigation = lookup_investigation(investigation_id)
    if investigation is None:
        raise HTTPException(status_code=404, detail=f"Investigation {investigation_id} was not found.")
    return investigation


@app.post("/investigations/{investigation_id}/review", status_code=201)
def post_investigation_review(investigation_id: UUID, payload: InvestigationReview):
    try:
        return save_review(investigation_id, payload.decision, payload.reason)
    except ForeignKeyViolation as error:
        raise HTTPException(status_code=404, detail=f"Investigation {investigation_id} was not found.") from error
    except UniqueViolation as error:
        raise HTTPException(status_code=409, detail="This investigation already has a review.") from error
