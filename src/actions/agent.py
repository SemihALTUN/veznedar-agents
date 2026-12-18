"""Action agent: understand the request, prepare a plan, and execute it only after approval.

Execution uses a role that can call two audited database functions and nothing else.
"""
import psycopg

from src import llm
from src.actions.plan import build_plan
from src.config import ACTOR_DATABASE_URL
from src.sql_agent.db import run_query

INTENT_SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": ["freeze_card", "unfreeze_card", "lower_kmh_limit", "unsupported"]},
        "card_type": {"type": "string", "enum": ["kredi", "banka", "unknown"]},
        "new_limit": {"type": ["number", "null"]},
    },
    "required": ["action", "card_type", "new_limit"],
}

INTENT_PROMPT = """Classify a Turkish bank customer's request into one action.
- freeze_card: block / temporarily close a card ("kartımı kapat", "kartımı dondur", "kartımı kaybettim")
- unfreeze_card: reopen a blocked card ("kartımı tekrar aç")
- lower_kmh_limit: reduce the overdraft limit (KMH, "ek hesap", "kredili mevduat"); put the amount in new_limit
- unsupported: anything else, including any change to a CREDIT CARD limit, raising any limit,
  money transfers and new products
card_type: "kredi", "banka", or "unknown" if not stated.

Request: {question}"""


def parse_intent(question: str) -> dict:
    try:
        intent = llm.chat_json(INTENT_PROMPT.format(question=question), INTENT_SCHEMA)
    except ValueError:
        return {"action": "unsupported", "card_type": "unknown", "new_limit": None}
    # KMH is an account, not a card: a limit request about a credit card is a card limit change, which is not offered.
    if intent["action"] == "lower_kmh_limit" and intent["card_type"] == "kredi":
        intent["action"] = "unsupported"
    return intent


def _lookup(customer_id: int) -> tuple[list[dict], list[dict]]:
    columns, rows = run_query("SELECT id, card_type, status FROM cards ORDER BY id", customer_id)
    cards = [dict(zip(columns, row)) for row in rows]
    columns, rows = run_query(
        "SELECT id, kmh_limit, balance FROM accounts WHERE account_type = 'kmh' ORDER BY id", customer_id)
    kmh = [dict(zip(columns, row)) for row in rows]
    return cards, kmh


def prepare(question: str, customer_id: int) -> dict:
    return build_plan(parse_intent(question), *_lookup(customer_id))


def execute(plan: dict, customer_id: int) -> str:
    """Run an approved plan through the audited database function. Returns a Turkish result message."""
    if plan["action"] in ("freeze_card", "unfreeze_card"):
        sql, params = "SELECT set_card_status(%s, %s)", (plan["target_id"], plan["args"]["status"])
        done = "Kartınız geçici olarak kapatıldı." if plan["action"] == "freeze_card" else "Kartınız tekrar kullanıma açıldı."
    else:
        sql, params = "SELECT lower_kmh_limit(%s, %s)", (plan["target_id"], plan["args"]["new_limit"])
        done = "KMH limitiniz güncellendi."

    try:
        with psycopg.connect(ACTOR_DATABASE_URL) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT set_config('app.customer_id', %s, true)", (str(customer_id),))
                cur.execute(sql, params)
            conn.commit()
    except psycopg.Error as exc:
        return f"İşlem tamamlanamadı: {str(exc).strip().splitlines()[0]}"
    return done + " İşlem kayıt altına alındı."
