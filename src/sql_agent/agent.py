"""Text-to-SQL agent: question -> SQL -> rows (-> short Turkish answer).

Flow: generate SQL, validate it, run it as the customer. If validation or the database
rejects it, the error goes back to the model once so it can correct the query.
"""
import json
import time
from datetime import date

import psycopg

from src import llm
from src.sql_agent.db import run_query
from src.sql_agent.schema import EXAMPLES, SCHEMA

MAX_ATTEMPTS = 2
MAX_ROWS_IN_PROMPT = 30

SQL_SCHEMA = {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]}

SQL_PROMPT = """You write one PostgreSQL SELECT query for a Turkish bank customer's question about their own data.
{schema}
Rules:
- Read-only: a single SELECT (or WITH ... SELECT). No other statements.
- Spending means direction = 'out'. Income means direction = 'in'.
- If the question names a company or brand (Netflix, Migros, Trendyol...), filter by merchant ILIKE '%name%',
  never by category. Use category only for spending types (market, restoran, fatura...).
- Use the exact category values listed. Account balances can be in TRY, USD or EUR: group balance totals by
  currency. Transactions are all in TRY and have no currency column.
- Relative dates use current_date (today is {today}). "Bu ay" = since date_trunc('month', current_date).
- Add a date filter ONLY when the question names a period. "En son" / "son ne zaman" = max(occurred_at) over all time.
- "Kaç kez", "kaç defa", "kaç tane" ask for a count: use count(*), not sum(amount).
- Give readable column aliases. Round money with round(..., 2).

Examples:{examples}
Question: {question}"""

ANSWER_PROMPT = """Answer the customer's question in Turkish in one to three sentences, using ONLY the query result.
Write amounts like 12.345,67 TL. If the result is empty, say no matching transactions were found.
Do not mention SQL, tables or columns.

Question: {question}
Columns: {columns}
Rows: {rows}"""


def generate_sql(question: str, error: str | None = None, previous_sql: str | None = None) -> str:
    prompt = SQL_PROMPT.format(schema=SCHEMA, examples=EXAMPLES, question=question, today=date.today().isoformat())
    if error:
        prompt += f"\n\nYour previous query failed.\nQuery: {previous_sql}\nError: {error}\nWrite a corrected query."
    return llm.chat_json(prompt, SQL_SCHEMA)["sql"].strip()


def answer_prompt(question: str, columns: list[str], rows: list[list]) -> str:
    shown = json.dumps(rows[:MAX_ROWS_IN_PROMPT], ensure_ascii=False)
    return ANSWER_PROMPT.format(question=question, columns=columns, rows=shown)


def query_data(question: str, customer_id: int) -> dict:
    """Generate and run SQL, retrying once on error. Never raises for a bad query."""
    sql, error, attempts = None, None, []
    for _ in range(MAX_ATTEMPTS):
        try:
            sql = generate_sql(question, error, sql)
            columns, rows = run_query(sql, customer_id)
            attempts.append({"sql": sql, "error": None})
            return {"ok": True, "sql": sql, "columns": columns, "rows": rows, "attempts": attempts}
        except (ValueError, psycopg.Error) as exc:  # ValueError covers UnsafeSQL and broken model output
            error = str(exc).strip().splitlines()[0]
            attempts.append({"sql": sql, "error": error})
    return {"ok": False, "sql": sql, "columns": [], "rows": [], "attempts": attempts}


def answer_with_sql(question: str, customer_id: int) -> dict:
    """Full Text-to-SQL turn for the terminal script: data plus a written answer."""
    start = time.time()
    result = query_data(question, customer_id)
    if result["ok"]:
        result["answer"] = llm.chat(answer_prompt(question, result["columns"], result["rows"])).strip()
    else:
        result["answer"] = "Bu soruyu hesap verilerinizden güvenli bir şekilde cevaplayamadım. Soruyu biraz farklı sorabilir misiniz?"
    result["latency_ms"] = int((time.time() - start) * 1000)
    return result
