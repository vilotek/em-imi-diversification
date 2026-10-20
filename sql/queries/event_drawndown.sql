WITH event_prices AS (
    SELECT
        e.event_name,
        i.ticker,
        p.trade_date,
        p.adj_close,
        (p.trade_date - e.date_start) AS day_num
    FROM market_events e
    JOIN prices_daily p
        ON p.trade_date BETWEEN (e.date_start - INTERVAL '60 days')
                             AND (e.date_end + INTERVAL '60 days')
                       
    JOIN instruments i ON i.instrument_id  = p.instrument_id
    WHERE e.event_name IN ('COVID-19 Global Crash', 'Russia''s Invasion of Ukraine')
),
with_base AS (
    SELECT
        event_name,
        ticker,
        trade_date,
        day_num,
        adj_close,
        FIRST_VALUE(adj_close) OVER (
            PARTITION BY event_name, ticker
            ORDER BY trade_date
        ) AS base_price
    FROM event_prices
)
SELECT
    event_name,
    ticker,
    trade_date,
    day_num,
    ROUND(((adj_close / base_price - 1) * 100)::numeric, 2) AS cum_return_pct
FROM with_base
ORDER BY event_name, ticker, trade_date;

