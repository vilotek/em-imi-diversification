-- Odstępy między kolejnymi sesjami większe niż 5 dni (zwykły weekend to max 3)
-- -- kandydaci na brakujące dane albo nietypowe przerwy w notowaniach.
WITH gaps AS (
    SELECT
        i.ticker,
        p.trade_date,
        p.trade_date - LAG(p.trade_date) OVER (
            PARTITION BY p.instrument_id ORDER BY p.trade_date
        ) AS gap_days
    FROM prices_daily p
    JOIN instruments i ON i.instrument_id = p.instrument_id
)
SELECT * FROM gaps WHERE gap_days > 5 ORDER BY ticker, trade_date;
