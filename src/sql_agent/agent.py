"""Text-to-SQL agent: question -> SQL -> rows -> short Turkish answer.

Flow: generate SQL, validate it, run it as the customer. If validation or the database
rejects it, the error goes back to the model once so it can correct the query.
"""
import json
import time
from datetime import date

import ollama
import psycopg

from src.config import CHAT_MODEL, OLLAMA_HOST
from src.sql_agent.db import run_query
from src.sql_agent.guard import UnsafeSQL
from src.sql_agent.schema import EXAMPLES, SCHEMA

_client = ollama.Client(host=OLLAMA_HOST)
MAX_ATTEMPTS = 2
MAX_ROWS_IN_PROMPT = 30

SQL_SCHEMA = {
    "type": "object",
    "properties": {"sql": {"type": "string"}},
    "required": ["sql"],
}

SQL_PROMPT = """You write one PostgreSQL SELECT query for a Turkish bank customer's question about their own data.
{schema}
Rules:
- Read-only: a single SELECT (or WITH ... SELECT). No other statements.
- Spending means direction = 'out'. Income means direction = 'in'.
- If the question names a company or brand (Netflix, Migros, Trendyol...), filter by merchant ILIKE '%name%',
  never by category. Use category only for spending types (market, restoran, fatura...).
- Use the exact category values listed. Never mix currencies: group money totals by currency.
- Relative dates use current_date (today is {today}). "Bu ay" = since date_trunc('month', current_date).
- Give readable column aliases. Round money with round(..., 2).

Examples:{examples}
Question: {question}"""

ANSWER_PROMPT = """Answer the customer's question in Turkish in one to three sentences, using ONLY the query result.
Write amounts like 12.345,67 TL. If the result is empty, say no matching transactions were found.
Do not mention SQL, tables or columns.

Question: {question}
Columns: {columns}
Rows: {rows}"""


def _chat(prompt: str, schema: dict | None = None) -> str:
    response = _client.chat(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        format=schema,
        think=False,
        options={"temperature": 0},
    )
    return response["message"]["content"]


def generate_sql(question: str, error: str | None = None, previous_sql: str | None = None) -> str:
    prompt = SQL_PROMPT.format(schema=SCHEMA, examples=EXAMPLES, question=question, today=date.today().isoformat())
    if error:
        prompt += f"\n\nYour previous query failed.\nQuery: {previous_sql}\nError: {error}\nWrite a corrected query."
    return json.loads(_chat(prompt, SQL_SCHEMA))["sql"].strip()


def summarize(question: str, columns: list[str], rows: list[list]) -> str:
    shown = rows[:MAX_ROWS_IN_PROMPT]
    return _chat(ANSWER_PROMPT.format(question=question, columns=columns, rows=json.dumps(shown, ensure_ascii=False))).strip()


def answer_with_sql(question: str, customer_id: int) -> dict:
    """Full Text-to-SQL turn. Never raises for a bad query; reports it in the result instead."""
    start = time.time()
    sql, error, attempts = None, None, []
    for _ in range(MAX_ATTEMPTS):
        sql = generate_sql(question, error, sql)
        try:
            columns, rows = run_query(sql, customer_id)
            attempts.append({"sql": sql, "error": None})
            return {
                "answer": summarize(question, columns, rows),
                "sql": sql,
                "columns": columns,
                "rows": rows,
                "attempts": attempts,
                "ok": True,
                "latency_ms": int((time.time() - start) * 1000),
            }
        except (UnsafeSQL, psycopg.Error) as exc:
            error = str(exc).strip().splitlines()[0]
            attempts.append({"sql": sql, "error": error})

    return {
        "answer": "Bu soruyu hesap verilerinizden güvenli bir şekilde cevaplayamadım. Soruyu biraz farklı sorabilir misiniz?",
        "sql": sql,
        "columns": [],
        "rows": [],
        "attempts": attempts,
        "ok": False,
        "latency_ms": int((time.time() - start) * 1000),
    }
