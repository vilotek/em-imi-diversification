WITH event_instruments AS (
    SELECT 
        e.event_name, 
        e.date_start, 
        e.date_end, 
        i.instrument_id AS instrument_id, 
        i.ticker
    FROM market_events e
    CROSS JOIN instruments i
    WHERE i.ticker IN ('EIMI.L', 'CSPX.L', 'VWRA.L')
),
-- 1. Znajdź najwyższy szczyt przed eventem
peaks AS (
    SELECT DISTINCT ON (ei.event_name, ei.instrument_id)
        ei.event_name, ei.date_start, ei.date_end, ei.instrument_id, ei.ticker,
        p.adj_close AS peak_price, 
        p.trade_date AS peak_date
    FROM event_instruments ei
    JOIN prices_daily p 
        ON p.instrument_id = ei.instrument_id 
        AND p.trade_date < ei.date_start
    ORDER BY ei.event_name, ei.instrument_id, p.adj_close DESC, p.trade_date DESC
),
-- 2. Znajdź najniższy dołek w oknie eventu (do roku po jego zakończeniu)
troughs AS (
    SELECT DISTINCT ON (pk.event_name, pk.instrument_id)
        pk.event_name, pk.instrument_id, pk.ticker, pk.peak_price, pk.peak_date,
        p.adj_close AS trough_price, 
        p.trade_date AS trough_date
    FROM peaks pk
    JOIN prices_daily p 
        ON p.instrument_id = pk.instrument_id 
        AND p.trade_date >= pk.date_start 
        AND p.trade_date <= (pk.date_end + INTERVAL '1 year')::date
    ORDER BY pk.event_name, pk.instrument_id, p.adj_close ASC, p.trade_date ASC
),
-- 3. Znajdź datę, w której cena wróciła powyżej szczytu
recoveries AS (
    SELECT DISTINCT ON (tr.event_name, tr.instrument_id)
        tr.event_name, tr.instrument_id, tr.ticker, tr.peak_price, tr.peak_date, tr.trough_price, tr.trough_date,
        p.trade_date AS recovery_date
    FROM troughs tr
    JOIN prices_daily p 
        ON p.instrument_id = tr.instrument_id 
        AND p.trade_date > tr.trough_date 
        AND p.adj_close >= tr.peak_price
    ORDER BY tr.event_name, tr.instrument_id, p.trade_date ASC
)
SELECT
    pk.event_name,
    pk.ticker,
    pk.peak_date,
    tr.trough_date,
    rec.recovery_date,
    (tr.trough_date - pk.peak_date) AS days_to_trough,
    (rec.recovery_date - tr.trough_date) AS days_to_recover,
    (rec.recovery_date - pk.peak_date) AS total_underwater_days
FROM peaks pk
JOIN troughs tr 
    ON pk.event_name = tr.event_name AND pk.instrument_id = tr.instrument_id
LEFT JOIN recoveries rec 
    ON pk.event_name = rec.event_name AND pk.instrument_id = rec.instrument_id
ORDER BY pk.event_name, pk.ticker;