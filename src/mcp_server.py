"""MCP server: lets MCP clients (Claude Desktop, Cursor, ...) use Veznedar's read-only tools.

Actions are deliberately not exposed. Changing an account needs a person to approve it
in the Veznedar UI, and an MCP client could call a tool without asking anyone.

Run:  python -m src.mcp_server        (stdio transport)
"""
from mcp.server.fastmcp import FastMCP

from src.config import DEMO_CUSTOMER_ID
from src.contract_client import ask_contracts
from src.sql_agent.agent import query_data
from src.sql_agent.db import run_query

mcp = FastMCP("veznedar")


@mcp.tool()
def ask_account_data(question: str) -> dict:
    """Answer a question about the demo customer's own accounts, cards and transactions.

    The question is turned into one read-only SQL query that runs under Row Level Security,
    so only this customer's rows are visible. Returns the SQL and the result rows.
    Example: "Geçen ay markete ne kadar harcadım?"
    """
    result = query_data(question, DEMO_CUSTOMER_ID)
    return {key: result[key] for key in ("ok", "sql", "columns", "rows")}


@mcp.tool()
def search_contracts(question: str) -> dict:
    """Answer a question about Turkish bank contracts (fees, interest, cancellation) with citations.

    Uses the BankRAG service, which must be running. Example: "Kredi kartı aidatı iade edilir mi?"
    """
    return ask_contracts(question)


@mcp.tool()
def list_cards() -> list[dict]:
    """List the demo customer's cards with their type, limit and status (aktif / gecici_kapali)."""
    columns, rows = run_query(
        "SELECT id, card_type, credit_limit, status FROM cards ORDER BY id", DEMO_CUSTOMER_ID)
    return [dict(zip(columns, row)) for row in rows]


if __name__ == "__main__":
    mcp.run()
