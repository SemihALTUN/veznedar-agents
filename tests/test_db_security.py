"""Database security, tested against a real PostgreSQL loaded with db/*.sql.

Skipped when no database is reachable. CI starts one; locally run `docker compose up -d` first.
Every test rolls back, so the database is left as it was.
"""
import os

import psycopg
import pytest

from src.config import ACTOR_DATABASE_URL, AGENT_DATABASE_URL

ADMIN_URL = os.getenv("EVAL_ADMIN_DATABASE_URL", "postgresql://bank:bank@localhost:5434/bankdata")
ME, OTHER = 1, 2

try:
    psycopg.connect(ADMIN_URL, connect_timeout=2).close()
except psycopg.OperationalError:
    pytest.skip("PostgreSQL is not running", allow_module_level=True)


def admin_one(sql, *params):
    with psycopg.connect(ADMIN_URL) as conn:
        return conn.execute(sql, params).fetchone()[0]


def as_customer(url, customer_id):
    conn = psycopg.connect(url)
    if customer_id is not None:
        conn.execute("SELECT set_config('app.customer_id', %s, true)", (str(customer_id),))
    return conn


def test_reader_sees_only_own_rows():
    with as_customer(AGENT_DATABASE_URL, ME) as conn:
        assert conn.execute("SELECT count(*) FROM customers").fetchone()[0] == 1
        owners = conn.execute("SELECT DISTINCT customer_id FROM transactions").fetchall()
        assert owners == [(ME,)]
        conn.rollback()


def test_reader_without_customer_sees_nothing():
    with as_customer(AGENT_DATABASE_URL, None) as conn:
        assert conn.execute("SELECT count(*) FROM accounts").fetchone()[0] == 0
        conn.rollback()


def test_reader_cannot_write():
    with as_customer(AGENT_DATABASE_URL, ME) as conn:
        with pytest.raises(psycopg.Error):
            conn.execute("DELETE FROM transactions")
        conn.rollback()


def test_actor_can_freeze_own_card_and_it_is_logged():
    # One admin transaction: act as agent_actor, then check the result as the owner, then roll everything back.
    with psycopg.connect(ADMIN_URL) as conn:
        card = conn.execute("SELECT min(id) FROM cards WHERE customer_id = %s", (ME,)).fetchone()[0]
        logged = conn.execute("SELECT count(*) FROM action_log").fetchone()[0]
        conn.execute("SET LOCAL ROLE agent_actor")
        conn.execute("SELECT set_config('app.customer_id', %s, true)", (str(ME),))
        assert conn.execute("SELECT set_card_status(%s, 'gecici_kapali')", (card,)).fetchone()[0] == "gecici_kapali"
        conn.execute("RESET ROLE")
        assert conn.execute("SELECT status FROM cards WHERE id = %s", (card,)).fetchone()[0] == "gecici_kapali"
        assert conn.execute("SELECT count(*) FROM action_log").fetchone()[0] == logged + 1
        conn.rollback()


def test_actor_cannot_touch_another_customers_card():
    card = admin_one("SELECT min(id) FROM cards WHERE customer_id = %s", OTHER)
    with as_customer(ACTOR_DATABASE_URL, ME) as conn:
        with pytest.raises(psycopg.Error, match="not found"):
            conn.execute("SELECT set_card_status(%s, 'gecici_kapali')", (card,))
        conn.rollback()


def test_actor_has_no_direct_table_access():
    with as_customer(ACTOR_DATABASE_URL, ME) as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("UPDATE cards SET status = 'gecici_kapali'")
        conn.rollback()


def test_kmh_limit_can_only_go_down():
    account, limit = None, None
    with psycopg.connect(ADMIN_URL) as conn:
        account, limit = conn.execute(
            "SELECT id, kmh_limit FROM accounts WHERE customer_id = %s AND account_type = 'kmh'", (ME,)).fetchone()
    with as_customer(ACTOR_DATABASE_URL, ME) as conn:
        with pytest.raises(psycopg.Error, match="between 0 and the current limit"):
            conn.execute("SELECT lower_kmh_limit(%s, %s)", (account, limit + 10000))
        conn.rollback()


def test_actor_needs_a_customer_in_session():
    card = admin_one("SELECT min(id) FROM cards WHERE customer_id = %s", ME)
    with as_customer(ACTOR_DATABASE_URL, None) as conn:
        with pytest.raises(psycopg.Error, match="No customer in session"):
            conn.execute("SELECT set_card_status(%s, 'aktif')", (card,))
        conn.rollback()
