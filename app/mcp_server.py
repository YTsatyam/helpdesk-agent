"""MCP server that exposes the helpdesk database as tools.

Deliberately NOT a generic "run any SQL" tool: each tool does one safe,
parameterised query. The agent connects to this over stdio.
"""
import psycopg2
from mcp.server.fastmcp import FastMCP

try:
    from app.config import DATABASE_URL
except ImportError:  # run directly as a script
    from config import DATABASE_URL

mcp = FastMCP("hr-db")


def _query(sql, params=()):
    with psycopg2.connect(DATABASE_URL) as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


@mcp.tool()
def get_employee(emp_id: str) -> dict:
    """Look up an employee by ID (e.g. E102): name, email, phone, department, manager."""
    rows = _query("SELECT * FROM employees WHERE emp_id = %s", (emp_id.upper(),))
    return rows[0] if rows else {"error": f"No employee with ID {emp_id}"}


@mcp.tool()
def get_leave_balance(emp_id: str, leave_type: str = "") -> list:
    """Leave balance for an employee. leave_type is 'casual', 'sick' or empty for all.
    Returns days_total, days_used and days_remaining."""
    sql = (
        "SELECT emp_id, leave_type, days_total, days_used, "
        "days_total - days_used AS days_remaining "
        "FROM leave_balance WHERE emp_id = %s"
    )
    params = [emp_id.upper()]
    if leave_type:
        sql += " AND leave_type = %s"
        params.append(leave_type.lower())
    rows = _query(sql, params)
    return rows or [{"error": f"No leave data for {emp_id}"}]


@mcp.tool()
def create_ticket(emp_id: str, category: str, description: str) -> dict:
    """Create a helpdesk ticket. category is 'HR' or 'IT'."""
    rows = _query(
        "INSERT INTO tickets (emp_id, category, description) "
        "VALUES (%s, %s, %s) RETURNING id, status",
        (emp_id.upper(), category.upper(), description),
    )
    return {"ticket_id": rows[0]["id"], "status": rows[0]["status"]}


if __name__ == "__main__":
    mcp.run()
