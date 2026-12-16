from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from app.db import connect


def list_ticket_investigations(ticket_id: str):
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT i.investigation_id, i.created_at, r.decision
            FROM support.investigations AS i
            LEFT JOIN support.investigation_reviews AS r USING (investigation_id)
            WHERE i.ticket_id = %s
            ORDER BY i.created_at DESC, i.investigation_id
            """,
            (ticket_id,),
        )
        return cursor.fetchall()


def save_investigation(ticket_id: str, diagnosis: dict):
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO support.investigations (investigation_id, ticket_id, diagnosis)
            VALUES (%s, %s, %s)
            RETURNING investigation_id, ticket_id, created_at, diagnosis
            """,
            (uuid4(), ticket_id, Jsonb(diagnosis)),
        )
        return cursor.fetchone()


def lookup_investigation(investigation_id: UUID):
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT i.investigation_id, i.ticket_id, i.created_at, i.diagnosis,
                (
                    SELECT jsonb_build_object(
                        'decision', r.decision, 'reason', r.reason, 'reviewed_at', r.reviewed_at
                    )
                    FROM support.investigation_reviews AS r
                    WHERE r.investigation_id = i.investigation_id
                ) AS review
            FROM support.investigations AS i
            WHERE i.investigation_id = %s
            """,
            (investigation_id,),
        )
        return cursor.fetchone()


def save_review(investigation_id: UUID, decision: str, reason: str):
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO support.investigation_reviews (investigation_id, decision, reason)
            VALUES (%s, %s, %s)
            RETURNING investigation_id, decision, reason, reviewed_at
            """,
            (investigation_id, decision, reason),
        )
        return cursor.fetchone()
