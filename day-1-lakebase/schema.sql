-- Schema for the Support Ticket Tracker (Lakebase / Postgres)
--
-- Run this once against your Lakebase database (e.g. databricks_postgres,
-- schema "public") before starting the app.
--
-- Note: the app generates new IDs itself with COALESCE(MAX(id), 0) + 1,
-- so the ID columns are plain integers rather than identity/serial columns.

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id       INTEGER      PRIMARY KEY,
    title           VARCHAR(32)  NOT NULL,
    status          VARCHAR(32)  NOT NULL DEFAULT 'open',
    created_by      VARCHAR(32)  NOT NULL,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    ticket_priority VARCHAR(32)  NOT NULL DEFAULT 'medium',

    -- Mirror the values the app accepts (STATUSES / PRIORITIES in app.py)
    CONSTRAINT tickets_status_check
        CHECK (status IN ('open', 'in_progress', 'resolved')),
    CONSTRAINT tickets_priority_check
        CHECK (ticket_priority IN ('low', 'medium', 'high', 'urgent'))
);

CREATE TABLE IF NOT EXISTS ticket_messages (
    message_id   INTEGER       PRIMARY KEY,
    ticket_id    INTEGER       NOT NULL REFERENCES tickets (ticket_id),
    message_text VARCHAR(200)  NOT NULL,
    author       VARCHAR(32)   NOT NULL,
    created_at   TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

-- The app looks up messages by ticket on every ticket view
CREATE INDEX IF NOT EXISTS idx_ticket_messages_ticket_id
    ON ticket_messages (ticket_id);