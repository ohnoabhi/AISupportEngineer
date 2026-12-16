CREATE TABLE IF NOT EXISTS support.investigation_reviews (
    investigation_id uuid PRIMARY KEY REFERENCES support.investigations (investigation_id),
    decision text NOT NULL CHECK (decision IN ('approve', 'reject', 'escalate')),
    reason text NOT NULL,
    reviewed_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
