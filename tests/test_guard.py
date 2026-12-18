import pytest

from src.sql_agent.guard import UnsafeSQL, validate, with_row_limit


@pytest.mark.parametrize("sql", [
    "SELECT sum(amount) FROM transactions WHERE category = 'market'",
    "select merchant, count(*) from transactions group by merchant order by 2 desc;",
    "WITH monthly AS (SELECT date_trunc('month', occurred_at) m, sum(amount) s FROM transactions GROUP BY 1) "
    "SELECT * FROM monthly",
    "SELECT a.balance FROM accounts a JOIN customers c ON c.id = a.customer_id",
    # Keywords inside string literals are data, not SQL.
    "SELECT count(*) FROM transactions WHERE merchant = 'Update Café; drop'",
    "-- monthly spend\nSELECT 1 FROM transactions",
])
def test_accepts_read_only_queries(sql):
    assert validate(sql)


@pytest.mark.parametrize("sql, reason", [
    ("DELETE FROM transactions", "SELECT or WITH"),
    ("SELECT 1; DROP TABLE transactions", "one statement"),
    ("SELECT * FROM pg_user", "System objects"),
    ("SELECT * FROM transactions WHERE 1 = (SELECT 1 FROM information_schema.tables LIMIT 1)", "System objects"),
    ("SELECT current_setting('app.customer_id')", "System objects"),
    ("SELECT set_config('app.customer_id', '2', false)", "System objects"),
    ("SELECT * INTO copy_table FROM transactions", "INTO"),
    ("WITH x AS (DELETE FROM transactions RETURNING *) SELECT * FROM x", "DELETE"),
    ("SELECT * FROM salaries", "Unknown table"),
    ("", "Empty"),
])
def test_rejects_unsafe_queries(sql, reason):
    with pytest.raises(UnsafeSQL, match=reason):
        validate(sql)


def test_row_limit_wraps_query():
    assert with_row_limit("SELECT 1", 50) == "SELECT * FROM (SELECT 1) AS q LIMIT 50"
