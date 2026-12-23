-- Audit log. Owned by the administrator: the application can only add rows.
CREATE TABLE IF NOT EXISTS audit.events (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    user_id INTEGER,
    action TEXT NOT NULL,
    patient_id INTEGER,
    allowed BOOLEAN NOT NULL
);

GRANT INSERT ON audit.events TO healthcare_app;
