"""MCP server that exposes the HR/IT Postgres database as a small set of typed tools.

Design choices:
- Narrow, purpose-built tools instead of a generic "run SQL" tool, so the LLM can never
  write arbitrary queries (no SQL injection surface, no reading tables it shouldn't).
- Every query is parameterised and the server connects as `mcp_reader`, a role that can
  only SELECT the HR/IT tables and INSERT tickets.
- Data minimisation: personal contact details (email, phone) are never returned.

Run:  python -m helpdesk.mcp_server.server     (streamable HTTP on MCP_HOST:MCP_PORT/mcp)
"""
from __future__ import annotations

import functools
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

import anyio
import psycopg
from psycopg.rows import dict_row
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from helpdesk.config import settings

EMP_ID_RE = re.compile(r"^E\d{3,5}$")
TICKET_ID_RE = re.compile(r"^TKT-\d{3,6}$")

mcp = FastMCP(
    "hr-it-postgres",
    instructions="Read-only access to Northwind employee, leave, IT asset and ticket data, "
    "plus a create_ticket tool.",
    host=settings.mcp_host,
    port=settings.mcp_port,
    # Stateless: every tool call is independent (no per-client session or background SSE stream).
    stateless_http=True,
    # The server is only reachable inside the docker network / localhost. Host-header
    # checks would reject the docker service name "mcp", so they are disabled here.
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


# ---------- helpers ----------

def _query(sql: str, params: tuple = (), *, write: bool = False) -> list[dict[str, Any]]:
    with psycopg.connect(settings.database_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() if cur.description else []
        if write:
            conn.commit()
    return [_jsonable(r) for r in rows]


def _jsonable(row: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            v = float(v)
        elif isinstance(v, (date, datetime)):
            v = v.isoformat()
        out[k] = v
    return out


def _normalise_emp_id(emp_id: str) -> str:
    emp_id = emp_id.strip().upper().replace(" ", "")
    if not EMP_ID_RE.match(emp_id):
        raise ValueError(f"'{emp_id}' is not a valid employee ID (expected e.g. E102).")
    return emp_id


def _employee_exists(emp_id: str) -> bool:
    return bool(_query("SELECT 1 FROM employees WHERE emp_id = %s", (emp_id,)))


def _not_found(emp_id: str) -> dict[str, Any]:
    return {"found": False, "error": f"No employee with ID {emp_id}."}


def _in_thread(fn):
    """Run a blocking psycopg tool in a worker thread so the MCP server's event loop stays free."""
    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        return await anyio.to_thread.run_sync(functools.partial(fn, *args, **kwargs))
    return wrapper


# ---------- tools ----------

@mcp.tool()
@_in_thread
def get_employee(emp_id: str) -> dict[str, Any]:
    """Look up an employee's work profile (name, department, designation, manager,
    location, joining date, employment status) by employee ID such as 'E102'.
    Contact details are intentionally not returned."""
    emp_id = _normalise_emp_id(emp_id)
    rows = _query(
        """
        SELECT e.emp_id, e.full_name, e.department, e.designation, e.location,
               e.date_of_joining, e.status, m.emp_id AS manager_id, m.full_name AS manager_name
        FROM employees e LEFT JOIN employees m ON m.emp_id = e.manager_id
        WHERE e.emp_id = %s
        """,
        (emp_id,),
    )
    return {"found": True, **rows[0]} if rows else _not_found(emp_id)


@mcp.tool()
@_in_thread
def get_leave_balance(
    emp_id: str,
    leave_type: Literal["casual", "sick", "earned", "all"] = "all",
    year: int | None = None,
) -> dict[str, Any]:
    """Get an employee's leave balance: entitled, carried forward, used and remaining days
    per leave type (casual, sick, earned). Defaults to the latest leave year on record.
    Use this for questions like 'how many leave days does E102 have left?'."""
    emp_id = _normalise_emp_id(emp_id)
    if not _employee_exists(emp_id):
        return _not_found(emp_id)
    if year is None:
        latest = _query("SELECT max(leave_year) AS y FROM leave_balances WHERE emp_id = %s", (emp_id,))
        year = latest[0]["y"]
    sql = """SELECT leave_type, entitled, carried_fwd, used, remaining
             FROM leave_balance_view WHERE emp_id = %s AND leave_year = %s"""
    params: tuple = (emp_id, year)
    if leave_type != "all":
        sql += " AND leave_type = %s"
        params += (leave_type,)
    rows = _query(sql + " ORDER BY leave_type", params)
    total = sum(r["remaining"] for r in rows)
    return {"found": True, "emp_id": emp_id, "leave_year": year, "balances": rows,
            "total_remaining": total}


@mcp.tool()
@_in_thread
def list_leave_requests(
    emp_id: str,
    status: Literal["pending", "approved", "rejected", "cancelled", "all"] = "all",
) -> dict[str, Any]:
    """List an employee's leave requests (dates, type, days, status)."""
    emp_id = _normalise_emp_id(emp_id)
    if not _employee_exists(emp_id):
        return _not_found(emp_id)
    sql = "SELECT request_id, leave_type, start_date, end_date, days, status FROM leave_requests WHERE emp_id = %s"
    params: tuple = (emp_id,)
    if status != "all":
        sql += " AND status = %s"
        params += (status,)
    return {"found": True, "emp_id": emp_id, "requests": _query(sql + " ORDER BY start_date", params)}


@mcp.tool()
@_in_thread
def list_it_assets(emp_id: str) -> dict[str, Any]:
    """List IT equipment assigned to an employee (laptop, monitor, headset...), with
    model, assignment date, warranty end date and status."""
    emp_id = _normalise_emp_id(emp_id)
    if not _employee_exists(emp_id):
        return _not_found(emp_id)
    rows = _query(
        """SELECT asset_id, asset_type, model, assigned_on, warranty_until, status
           FROM it_assets WHERE emp_id = %s ORDER BY asset_type""",
        (emp_id,),
    )
    return {"found": True, "emp_id": emp_id, "assets": rows}


@mcp.tool()
@_in_thread
def get_tickets(emp_id: str | None = None, ticket_id: str | None = None) -> dict[str, Any]:
    """Get helpdesk tickets, either one ticket by ID (e.g. 'TKT-0999') or all tickets
    raised by an employee."""
    if ticket_id:
        ticket_id = ticket_id.strip().upper()
        if not TICKET_ID_RE.match(ticket_id):
            raise ValueError(f"'{ticket_id}' is not a valid ticket ID (expected e.g. TKT-0999).")
        rows = _query("SELECT * FROM tickets WHERE ticket_id = %s", (ticket_id,))
        return {"found": bool(rows), "tickets": rows}
    if emp_id:
        emp_id = _normalise_emp_id(emp_id)
        rows = _query("SELECT * FROM tickets WHERE emp_id = %s ORDER BY created_at DESC", (emp_id,))
        return {"found": bool(rows), "tickets": rows}
    raise ValueError("Provide either emp_id or ticket_id.")


@mcp.tool()
@_in_thread
def create_ticket(
    emp_id: str,
    category: Literal["hr", "it"],
    summary: str,
    priority: Literal["low", "medium", "high"] = "medium",
) -> dict[str, Any]:
    """Create a helpdesk ticket for an HR or IT issue that the agent cannot resolve
    (e.g. lost laptop, MFA device lost, a policy question not covered by the documents).
    Only call this when the user asks for a ticket or agrees to raise one."""
    emp_id = _normalise_emp_id(emp_id)
    if not _employee_exists(emp_id):
        return _not_found(emp_id)
    summary = summary.strip()[:300]
    if len(summary) < 5:
        raise ValueError("Summary is too short.")
    rows = _query(
        """INSERT INTO tickets (ticket_id, emp_id, category, priority, summary)
           VALUES ('TKT-' || lpad(nextval('ticket_seq')::text, 4, '0'), %s, %s, %s, %s)
           RETURNING ticket_id, status, created_at""",
        (emp_id, category, priority, summary),
        write=True,
    )
    return {"created": True, **rows[0], "category": category, "priority": priority}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
