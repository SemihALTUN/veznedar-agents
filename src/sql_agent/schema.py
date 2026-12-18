"""The schema description the model sees. Kept short: tables, columns and the exact values."""

MERCHANTS = (
    "Migros, A101, BİM, Şok, CarrefourSA, Yemeksepeti, Getir Yemek, Starbucks, Simit Sarayı, Shell, Opet, BP, "
    "Trendyol, Hepsiburada, Amazon TR, İstanbulkart, Uber, BiTaksi, Eczane, LC Waikiki, Koton, Biletix, "
    "Paribu Cineverse, Netflix, Spotify, İGDAŞ, CK Enerji, İSKİ, Turkcell, Kira ödemesi, Maaş ödemesi, ATM nakit çekim"
)

SCHEMA = f"""
PostgreSQL tables (all rows already belong to the current customer; never filter by customer_id or by name):

customers(id, full_name, city, segment ['bireysel','premium'], created_at date)
accounts(id, account_type ['vadesiz','vadeli','kmh'], currency ['TRY','USD','EUR'],
         balance numeric -- negative on a kmh account means overdraft debt,
         kmh_limit numeric -- only for kmh accounts, opened_at date)
cards(id, card_type ['kredi','banka'], status ['aktif','gecici_kapali'], credit_limit numeric -- only kredi,
      statement_day int, opened_at date)
transactions(id, account_id, card_id, occurred_at timestamp, amount numeric -- always positive,
             direction ['in','out'] -- out = spending/payment, in = income,
             category ['market','restoran','akaryakıt','e-ticaret','ulaşım','sağlık','giyim','eğlence',
                       'fatura','abonelik','kira','nakit','maaş'],
             merchant text -- one of: {MERCHANTS},
             channel ['kart','havale','fatura','atm','maas'])
"""

EXAMPLES = """
Question: Geçen ay markete ne kadar harcadım?
SQL: SELECT round(sum(amount), 2) AS toplam FROM transactions WHERE direction = 'out' AND category = 'market'
     AND occurred_at >= date_trunc('month', current_date) - interval '1 month'
     AND occurred_at < date_trunc('month', current_date)

Question: Trendyol'a bu ay ne kadar ödedim?
SQL: SELECT round(sum(amount), 2) AS toplam FROM transactions WHERE direction = 'out' AND merchant ILIKE '%trendyol%'
     AND occurred_at >= date_trunc('month', current_date)

Question: Bu ay kaç kez Starbucks'a gittim?
SQL: SELECT count(*) AS adet FROM transactions WHERE direction = 'out' AND merchant ILIKE '%starbucks%'
     AND occurred_at >= date_trunc('month', current_date)

Question: En çok harcama yaptığım 5 yer hangisi?
SQL: SELECT merchant, round(sum(amount), 2) AS toplam FROM transactions WHERE direction = 'out'
     GROUP BY merchant ORDER BY toplam DESC LIMIT 5

Question: Hesaplarımdaki toplam bakiye ne kadar?
SQL: SELECT currency, round(sum(balance), 2) AS toplam FROM accounts GROUP BY currency
"""
