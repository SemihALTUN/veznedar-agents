-- Synthetic retail-banking data for the Text-to-SQL agent.
-- Every row carries customer_id so Row Level Security can scope the agent to one customer.

CREATE TABLE customers (
    id          serial PRIMARY KEY,
    full_name   text NOT NULL,
    city        text NOT NULL,
    segment     text NOT NULL CHECK (segment IN ('bireysel', 'premium')),
    created_at  date NOT NULL
);

CREATE TABLE accounts (
    id           serial PRIMARY KEY,
    customer_id  int NOT NULL REFERENCES customers(id),
    account_type text NOT NULL CHECK (account_type IN ('vadesiz', 'vadeli', 'kmh')),
    currency     text NOT NULL CHECK (currency IN ('TRY', 'USD', 'EUR')),
    balance      numeric(14, 2) NOT NULL,
    kmh_limit    numeric(14, 2),
    opened_at    date NOT NULL
);

CREATE TABLE cards (
    id            serial PRIMARY KEY,
    customer_id   int NOT NULL REFERENCES customers(id),
    card_type     text NOT NULL CHECK (card_type IN ('kredi', 'banka')),
    credit_limit  numeric(14, 2),
    statement_day int CHECK (statement_day BETWEEN 1 AND 28),
    opened_at     date NOT NULL
);

CREATE TABLE transactions (
    id           bigserial PRIMARY KEY,
    customer_id  int NOT NULL REFERENCES customers(id),
    account_id   int REFERENCES accounts(id),
    card_id      int REFERENCES cards(id),
    occurred_at  timestamp NOT NULL,
    amount       numeric(12, 2) NOT NULL CHECK (amount > 0),
    direction    text NOT NULL CHECK (direction IN ('in', 'out')),
    category     text NOT NULL,
    merchant     text NOT NULL,
    channel      text NOT NULL CHECK (channel IN ('kart', 'havale', 'fatura', 'atm', 'maas'))
);

CREATE INDEX ON transactions (customer_id, occurred_at);
CREATE INDEX ON transactions (customer_id, category);
