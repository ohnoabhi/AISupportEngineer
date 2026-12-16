CREATE TABLE IF NOT EXISTS support.investigations (
    investigation_id uuid PRIMARY KEY,
    ticket_id text NOT NULL REFERENCES support.tickets (ticket_id),
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    diagnosis jsonb NOT NULL
);
