-- Deterministic seed: same rows on every machine. Transactions cover the last 365 days.
SELECT setseed(0.42);

INSERT INTO customers (full_name, city, segment, created_at)
SELECT
    (ARRAY['Ayşe','Mehmet','Zeynep','Mustafa','Elif','Ahmet','Fatma','Emre','Merve','Burak','Esra','Can'])[1 + floor(random() * 12)::int]
      || ' ' ||
    (ARRAY['Yılmaz','Kaya','Demir','Şahin','Çelik','Yıldız','Aydın','Öztürk','Arslan','Doğan','Koç','Kurt'])[1 + floor(random() * 12)::int],
    (ARRAY['İstanbul','Ankara','İzmir','Bursa','Antalya','Konya'])[1 + floor(random() * 6)::int],
    CASE WHEN random() < 0.2 THEN 'premium' ELSE 'bireysel' END,
    current_date - (365 * 2 + floor(random() * 2000))::int
FROM generate_series(1, 60);

-- The demo customer used in examples.
UPDATE customers SET full_name = 'Ayşe Yılmaz', city = 'İstanbul', segment = 'bireysel' WHERE id = 1;

INSERT INTO accounts (customer_id, account_type, currency, balance, kmh_limit, opened_at)
SELECT c.id, 'vadesiz', 'TRY', round((2000 + random() * 60000)::numeric, 2), NULL::numeric, c.created_at FROM customers c
UNION ALL
SELECT c.id, 'vadeli', 'TRY', round((20000 + random() * 400000)::numeric, 2), NULL, c.created_at + 30 FROM customers c WHERE c.id = 1 OR random() < 0.5
UNION ALL
SELECT c.id, 'kmh', 'TRY', round((-random() * 8000)::numeric, 2), (ARRAY[10000, 20000, 30000])[1 + floor(random() * 3)::int], c.created_at + 60
FROM customers c WHERE c.id = 1 OR random() < 0.3
UNION ALL
SELECT c.id, 'vadesiz', 'USD', round((100 + random() * 5000)::numeric, 2), NULL, c.created_at + 90 FROM customers c WHERE c.segment = 'premium';

INSERT INTO cards (customer_id, card_type, credit_limit, statement_day, opened_at)
SELECT c.id, 'banka', NULL::numeric, NULL::int, c.created_at FROM customers c
UNION ALL
SELECT c.id, 'kredi', (ARRAY[25000, 50000, 75000, 120000])[1 + floor(random() * 4)::int], 1 + floor(random() * 28)::int, c.created_at + 15
FROM customers c WHERE c.id = 1 OR random() < 0.7;

-- Merchant catalogue: category, merchant, min and max amount (TRY).
CREATE TEMP TABLE merchant_catalog (category text, merchant text, lo numeric, hi numeric, weight int);
INSERT INTO merchant_catalog VALUES
    ('market', 'Migros', 120, 1800, 6), ('market', 'A101', 60, 900, 6), ('market', 'BİM', 50, 800, 6),
    ('market', 'Şok', 40, 600, 4), ('market', 'CarrefourSA', 150, 2000, 3),
    ('restoran', 'Yemeksepeti', 150, 900, 5), ('restoran', 'Getir Yemek', 120, 800, 4),
    ('restoran', 'Starbucks', 90, 400, 4), ('restoran', 'Simit Sarayı', 60, 300, 3),
    ('akaryakıt', 'Shell', 600, 3000, 3), ('akaryakıt', 'Opet', 500, 2800, 3), ('akaryakıt', 'BP', 500, 2500, 2),
    ('e-ticaret', 'Trendyol', 150, 4500, 5), ('e-ticaret', 'Hepsiburada', 200, 6000, 4), ('e-ticaret', 'Amazon TR', 150, 3500, 2),
    ('ulaşım', 'İstanbulkart', 50, 500, 4), ('ulaşım', 'Uber', 150, 700, 2), ('ulaşım', 'BiTaksi', 120, 600, 2),
    ('sağlık', 'Eczane', 100, 1500, 2), ('giyim', 'LC Waikiki', 250, 2500, 2), ('giyim', 'Koton', 300, 2200, 2),
    ('eğlence', 'Biletix', 300, 2500, 1), ('eğlence', 'Paribu Cineverse', 200, 700, 2);

CREATE TEMP TABLE weighted_merchants AS
SELECT m.* FROM merchant_catalog m, generate_series(1, m.weight);

-- Daily card spending: 0-2 purchases a day per customer.
INSERT INTO transactions (customer_id, card_id, occurred_at, amount, direction, category, merchant, channel)
SELECT d.customer_id, d.card_id,
       d.day + make_interval(hours => 8 + floor(random() * 14)::int, mins => floor(random() * 60)::int),
       round((m.lo + random() * (m.hi - m.lo))::numeric, 2), 'out', m.category, m.merchant, 'kart'
FROM (
    SELECT c.id AS customer_id,
           (SELECT k.id FROM cards k WHERE k.customer_id = c.id ORDER BY k.card_type = 'kredi' DESC, random() LIMIT 1) AS card_id,
           g.day::date AS day, n
    FROM customers c
    CROSS JOIN generate_series(current_date - 364, current_date, interval '1 day') AS g(day)
    CROSS JOIN generate_series(1, 2) AS n
) d
CROSS JOIN LATERAL (SELECT * FROM weighted_merchants w WHERE d.n > 0 ORDER BY random() LIMIT 1) m
WHERE random() < 0.55;

-- Monthly items: salary (in), rent and bills (out), subscriptions.
CREATE TEMP TABLE months AS
SELECT date_trunc('month', g)::date AS m FROM generate_series(current_date - 364, current_date, interval '1 month') g;

CREATE TEMP TABLE profile AS
SELECT c.id AS customer_id,
       (SELECT a.id FROM accounts a WHERE a.customer_id = c.id AND a.account_type = 'vadesiz' AND a.currency = 'TRY' LIMIT 1) AS account_id,
       (SELECT k.id FROM cards k WHERE k.customer_id = c.id ORDER BY k.card_type = 'kredi' DESC LIMIT 1) AS card_id,
       round((30000 + random() * 90000)::numeric, -2) AS salary,
       round((12000 + random() * 25000)::numeric, -2) AS rent,
       random() < 0.7 AS has_netflix, random() < 0.6 AS has_spotify
FROM customers c;

-- Keep the demo customer's numbers realistic.
UPDATE profile SET salary = 68000, rent = 19500, has_netflix = true, has_spotify = true WHERE customer_id = 1;

INSERT INTO transactions (customer_id, account_id, occurred_at, amount, direction, category, merchant, channel)
SELECT p.customer_id, p.account_id, mo.m + 14 + time '09:00', p.salary, 'in', 'maaş', 'Maaş ödemesi', 'maas'
FROM profile p, months mo WHERE mo.m + 14 <= current_date
UNION ALL
SELECT p.customer_id, p.account_id, mo.m + 2 + time '10:30', p.rent, 'out', 'kira', 'Kira ödemesi', 'havale'
FROM profile p, months mo WHERE mo.m + 2 <= current_date
UNION ALL
SELECT p.customer_id, p.account_id, mo.m + b.day_offset + time '12:00',
       round((b.lo + random() * (b.hi - b.lo))::numeric, 2), 'out', 'fatura', b.merchant, 'fatura'
FROM profile p, months mo,
     (VALUES ('İGDAŞ', 9, 200, 2500), ('CK Enerji', 11, 300, 1800), ('İSKİ', 12, 150, 600), ('Turkcell', 20, 350, 750)) AS b(merchant, day_offset, lo, hi)
WHERE mo.m + b.day_offset <= current_date;

INSERT INTO transactions (customer_id, card_id, occurred_at, amount, direction, category, merchant, channel)
SELECT p.customer_id, p.card_id, mo.m + 4 + time '03:00', 229.99, 'out', 'abonelik', 'Netflix', 'kart'
FROM profile p, months mo WHERE p.has_netflix AND mo.m + 4 <= current_date
UNION ALL
SELECT p.customer_id, p.card_id, mo.m + 7 + time '03:00', 99.99, 'out', 'abonelik', 'Spotify', 'kart'
FROM profile p, months mo WHERE p.has_spotify AND mo.m + 7 <= current_date;

-- Occasional cash withdrawals.
INSERT INTO transactions (customer_id, account_id, occurred_at, amount, direction, category, merchant, channel)
SELECT p.customer_id, p.account_id, g::date + time '18:00', (ARRAY[500, 1000, 2000, 3000])[1 + floor(random() * 4)::int],
       'out', 'nakit', 'ATM nakit çekim', 'atm'
FROM profile p CROSS JOIN generate_series(current_date - 364, current_date, interval '1 day') g
WHERE random() < 0.04;
