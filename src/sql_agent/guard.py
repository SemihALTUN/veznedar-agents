"""First line of defence for LLM-generated SQL.

The database is the real boundary (read-only role, Row Level Security, statement
timeout). This check rejects obviously wrong queries early, with a message the
model can use to correct itself.
"""
import re

ALLOWED_TABLES = {"customers", "accounts", "cards", "transactions"}
MAX_ROWS = 200

FORBIDDEN = re.compile(
    r"\b(insert|update|delete|merge|drop|alter|create|truncate|grant|revoke|copy|call|do|execute|"
    r"prepare|set|reset|vacuum|analyze|lock|listen|notify|refresh|comment|security|into)\b",
    re.IGNORECASE,
)
SYSTEM_OBJECTS = re.compile(r"\b(pg_\w+|information_schema|current_setting|set_config|dblink\w*|lo_\w+)\b", re.IGNORECASE)
TABLE_REFS = re.compile(r"\b(?:from|join)\s+([a-zA-Z_][\w.]*)", re.IGNORECASE)
CTE_NAMES = re.compile(r"(?:\bwith\s+(?:recursive\s+)?|,\s*)([a-zA-Z_]\w*)\s+as\s*\(", re.IGNORECASE)


class UnsafeSQL(ValueError):
    """Raised when generated SQL is not a single, read-only query on the allowed tables."""


def _strip(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", " ", sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    return sql.strip().rstrip(";").strip()


def _without_strings(sql: str) -> str:
    """Blank out string literals so words inside them ('Kira ödemesi') are not treated as SQL."""
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def validate(sql: str) -> str:
    """Return the cleaned query, or raise UnsafeSQL with a reason the model can act on."""
    cleaned = _strip(sql)
    if not cleaned:
        raise UnsafeSQL("Empty query.")
    code = _without_strings(cleaned)
    if ";" in code:
        raise UnsafeSQL("Only one statement is allowed.")
    if not re.match(r"^\s*(select|with)\b", code, re.IGNORECASE):
        raise UnsafeSQL("The query must start with SELECT or WITH.")
    if match := FORBIDDEN.search(code):
        raise UnsafeSQL(f"Keyword not allowed: {match.group(1).upper()}.")
    if match := SYSTEM_OBJECTS.search(code):
        raise UnsafeSQL(f"System objects are not allowed: {match.group(1)}.")

    ctes = {name.lower() for name in CTE_NAMES.findall(code)}
    for table in TABLE_REFS.findall(code):
        name = table.lower().split(".")[-1]
        if name not in ALLOWED_TABLES and name not in ctes:
            raise UnsafeSQL(f"Unknown table: {table}. Allowed: {', '.join(sorted(ALLOWED_TABLES))}.")
    return cleaned


def with_row_limit(sql: str, limit: int = MAX_ROWS) -> str:
    """Wrap the query so it can never return more than `limit` rows."""
    return f"SELECT * FROM ({sql}) AS q LIMIT {int(limit)}"
