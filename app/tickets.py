from uuid import uuid4

from app.db import connect
from app.schemas import TicketCreate, TicketUpdate


def list_recent_tickets():
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT ticket_id, subject, customer_id, created_at
                FROM support.tickets
                ORDER BY created_at DESC, ticket_id DESC
                LIMIT 20
                """
            )
            return cursor.fetchall()


def lookup_ticket(ticket_id: str):
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT ticket_id, order_id, customer_id, subject, body AS complaint, created_at
                FROM support.tickets
                WHERE ticket_id = %s
                """,
                (ticket_id,),
            )
            ticket = cursor.fetchone()
            if ticket is None:
                return None

            order_id = ticket["order_id"]
            complaint = ticket["complaint"]
            ticket["payments"] = []
            ticket["logs"] = []
            if order_id is None:
                # Missing-order tickets can still include an internal checkout reference.
                cursor.execute(
                    """
                    SELECT order_id
                    FROM support.orders
                    WHERE customer_id = %s AND position(checkout_ref IN %s) > 0
                    """,
                    (ticket["customer_id"], complaint),
                )
                matching_orders = cursor.fetchall()
                if len(matching_orders) != 1:
                    return ticket
                order_id = matching_orders[0]["order_id"]
                ticket["order_id"] = order_id

            cursor.execute(
                """
                SELECT payment_id, status, event_at
                FROM support.payments
                WHERE order_id = %s
                ORDER BY event_at ASC, payment_id ASC
                """,
                (order_id,),
            )
            ticket["payments"] = cursor.fetchall()

            cursor.execute(
                """
                SELECT log_id, event_at, service, event, message
                FROM support.logs
                WHERE order_id = %s
                ORDER BY event_at ASC, log_id ASC
                """,
                (order_id,),
            )
            ticket["logs"] = cursor.fetchall()
            return ticket


def create_ticket(payload: TicketCreate):
    ticket_id = f"TKT-{uuid4().hex}"
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO support.tickets
                    (ticket_id, customer_id, order_id, created_at, channel, subject, body)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP, 'web', %s, %s)
                RETURNING ticket_id, customer_id, order_id, created_at, subject, body AS complaint
                """,
                (ticket_id, payload.customer_id, payload.order_id, payload.subject, payload.complaint),
            )
            ticket = cursor.fetchone()
    return ticket


def update_ticket(ticket_id: str, payload: TicketUpdate):
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE support.tickets
                SET subject = COALESCE(%s, subject), body = COALESCE(%s, body)
                WHERE ticket_id = %s
                RETURNING ticket_id, customer_id, order_id, created_at, subject, body AS complaint
                """,
                (payload.subject, payload.complaint, ticket_id),
            )
            ticket = cursor.fetchone()
    return ticket


