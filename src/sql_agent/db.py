"""Run a validated query as one customer, inside a read-only transaction."""
from decimal import Decimal
from datetime import date, datetime

import psycopg

from src.config import AGENT_DATABASE_URL
from src.sql_agent.guard import validate, with_row_limit


def _plain(value):
    """Make values JSON-friendly for the API and the LLM prompt."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def run_query(sql: str, customer_id: int) -> tuple[list[str], list[list]]:
    """Validate, scope to `customer_id` and execute. Returns (columns, rows)."""
    query = with_row_limit(validate(sql))
    with psycopg.connect(AGENT_DATABASE_URL) as conn:
        with conn.cursor() as cur:
            # Local to this transaction: Row Level Security reads it in every policy.
            cur.execute("SELECT set_config('app.customer_id', %s, true)", (str(customer_id),))
            cur.execute(query)
            columns = [d.name for d in cur.description]
            rows = [[_plain(v) for v in row] for row in cur.fetchall()]
        conn.rollback()  # read-only either way; nothing to keep
    return columns, rows
