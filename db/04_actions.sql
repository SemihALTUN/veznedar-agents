-- Actions the agent may carry out after the customer approves them.
-- The agent never gets UPDATE rights on tables: it can only call these functions, which check
-- ownership through the session's app.customer_id, validate input and write an audit log entry.

ALTER TABLE cards ADD COLUMN status text NOT NULL DEFAULT 'aktif'
    CHECK (status IN ('aktif', 'gecici_kapali'));

CREATE TABLE action_log (
    id          bigserial PRIMARY KEY,
    customer_id int NOT NULL REFERENCES customers(id),
    action      text NOT NULL,
    target_id   int NOT NULL,
    details     jsonb NOT NULL,
    created_at  timestamp NOT NULL DEFAULT now()
);

GRANT SELECT ON action_log TO agent_reader;
ALTER TABLE action_log ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_actions ON action_log FOR SELECT TO agent_reader
    USING (customer_id = nullif(current_setting('app.customer_id', true), '')::int);

CREATE FUNCTION set_card_status(p_card_id int, p_status text) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE
    cid int := nullif(current_setting('app.customer_id', true), '')::int;
BEGIN
    IF cid IS NULL THEN RAISE EXCEPTION 'No customer in session'; END IF;
    IF p_status NOT IN ('aktif', 'gecici_kapali') THEN RAISE EXCEPTION 'Invalid status: %', p_status; END IF;

    UPDATE cards SET status = p_status WHERE id = p_card_id AND customer_id = cid;
    IF NOT FOUND THEN RAISE EXCEPTION 'Card % not found for this customer', p_card_id; END IF;

    INSERT INTO action_log (customer_id, action, target_id, details)
    VALUES (cid, 'set_card_status', p_card_id, jsonb_build_object('status', p_status));
    RETURN p_status;
END $$;

-- The agent may only LOWER an overdraft limit; raising it needs a credit decision.
CREATE FUNCTION lower_kmh_limit(p_account_id int, p_new_limit numeric) RETURNS numeric
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE
    cid int := nullif(current_setting('app.customer_id', true), '')::int;
    old_limit numeric;
    used numeric;
BEGIN
    IF cid IS NULL THEN RAISE EXCEPTION 'No customer in session'; END IF;

    SELECT kmh_limit, greatest(-balance, 0) INTO old_limit, used
    FROM accounts WHERE id = p_account_id AND customer_id = cid AND account_type = 'kmh';
    IF NOT FOUND THEN RAISE EXCEPTION 'KMH account % not found for this customer', p_account_id; END IF;
    IF p_new_limit < 0 OR p_new_limit >= old_limit THEN
        RAISE EXCEPTION 'New limit must be between 0 and the current limit (%)', old_limit;
    END IF;
    IF p_new_limit < used THEN
        RAISE EXCEPTION 'New limit cannot be below the amount in use (%)', used;
    END IF;

    UPDATE accounts SET kmh_limit = p_new_limit WHERE id = p_account_id;
    INSERT INTO action_log (customer_id, action, target_id, details)
    VALUES (cid, 'lower_kmh_limit', p_account_id, jsonb_build_object('old', old_limit, 'new', p_new_limit));
    RETURN p_new_limit;
END $$;

CREATE ROLE agent_actor LOGIN PASSWORD 'actor';
GRANT USAGE ON SCHEMA public TO agent_actor;
REVOKE ALL ON FUNCTION set_card_status(int, text), lower_kmh_limit(int, numeric) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION set_card_status(int, text), lower_kmh_limit(int, numeric) TO agent_actor;
ALTER ROLE agent_actor SET statement_timeout = '5s';
