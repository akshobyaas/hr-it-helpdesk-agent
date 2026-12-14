-- Schema for the HR/IT helpdesk demo database.
-- Runs automatically on first start of the postgres container (docker-entrypoint-initdb.d).

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE employees (
    emp_id          TEXT PRIMARY KEY,              -- e.g. 'E102'
    full_name       TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE,
    phone           TEXT,
    department      TEXT NOT NULL,
    designation     TEXT NOT NULL,
    manager_id      TEXT REFERENCES employees(emp_id),
    location        TEXT NOT NULL,
    date_of_joining DATE NOT NULL,
    status          TEXT NOT NULL DEFAULT 'active' -- active | on_notice | exited
);

CREATE TABLE leave_balances (
    emp_id      TEXT NOT NULL REFERENCES employees(emp_id),
    leave_year  INT  NOT NULL,
    leave_type  TEXT NOT NULL CHECK (leave_type IN ('casual', 'sick', 'earned')),
    entitled    NUMERIC(4,1) NOT NULL,
    carried_fwd NUMERIC(4,1) NOT NULL DEFAULT 0,
    used        NUMERIC(4,1) NOT NULL DEFAULT 0,
    PRIMARY KEY (emp_id, leave_year, leave_type)
);

CREATE TABLE leave_requests (
    request_id  SERIAL PRIMARY KEY,
    emp_id      TEXT NOT NULL REFERENCES employees(emp_id),
    leave_type  TEXT NOT NULL,
    start_date  DATE NOT NULL,
    end_date    DATE NOT NULL,
    days        NUMERIC(4,1) NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled'))
);

CREATE TABLE it_assets (
    asset_id    TEXT PRIMARY KEY,
    emp_id      TEXT REFERENCES employees(emp_id),
    asset_type  TEXT NOT NULL,                     -- laptop | monitor | phone | headset
    model       TEXT NOT NULL,
    serial_no   TEXT NOT NULL,
    assigned_on DATE,
    warranty_until DATE,
    status      TEXT NOT NULL DEFAULT 'assigned'   -- assigned | in_repair | returned
);

CREATE TABLE tickets (
    ticket_id   TEXT PRIMARY KEY,
    emp_id      TEXT REFERENCES employees(emp_id),
    category    TEXT NOT NULL CHECK (category IN ('hr', 'it')),
    priority    TEXT NOT NULL CHECK (priority IN ('low', 'medium', 'high')),
    summary     TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'open',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE SEQUENCE ticket_seq START 1001;

-- RAG store: HR/IT policy chunks with Gemini embeddings (768 dims).
CREATE TABLE policy_chunks (
    id          SERIAL PRIMARY KEY,
    source      TEXT NOT NULL,                     -- file name, e.g. leave_policy.md
    doc_title   TEXT NOT NULL,
    section     TEXT NOT NULL,
    content     TEXT NOT NULL,
    embedding   vector(768) NOT NULL
);
CREATE INDEX policy_chunks_embedding_idx ON policy_chunks USING hnsw (embedding vector_cosine_ops);

-- Convenience view the MCP server reads from.
CREATE VIEW leave_balance_view AS
SELECT emp_id, leave_year, leave_type, entitled, carried_fwd, used,
       (entitled + carried_fwd - used) AS remaining
FROM leave_balances;
