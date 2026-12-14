#!/bin/bash
# Least-privilege role for the MCP server: it can read HR/IT tables and create tickets,
# nothing else. The agent never gets the superuser credentials.
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE ROLE mcp_reader LOGIN PASSWORD '${MCP_DB_PASSWORD:-mcp_reader_pw}';
    GRANT CONNECT ON DATABASE ${POSTGRES_DB} TO mcp_reader;
    GRANT USAGE ON SCHEMA public TO mcp_reader;
    GRANT SELECT ON employees, leave_balances, leave_balance_view, leave_requests, it_assets, tickets TO mcp_reader;
    GRANT INSERT ON tickets TO mcp_reader;
    GRANT USAGE ON SEQUENCE ticket_seq TO mcp_reader;
    -- The API also uses this role, read-only, for vector search over the policy docs.
    GRANT SELECT ON policy_chunks TO mcp_reader;
EOSQL
