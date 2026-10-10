WITH yearly AS (
    SELECT
        i.ticker,
        EXTRACT(YEAR FROM r.trade_date) AS year,
        FIRST_VALUE(r.adj_close) OVER (
            PARTITION BY i.ticker, EXTRACT(YEAR FROM r.trade_date)
            ORDER BY r.trade_date
        ) AS first_close,
        LAST_VALUE(r.adj_close) OVER (
            PARTITION BY i.ticker, EXTRACT(YEAR FROM r.trade_date)
            ORDER BY r.trade_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
        ) AS last_close
    FROM v_returns_daily r
    JOIN instruments i ON i.instrument_id = r.instrument_id
)
SELECT DISTINCT
    ticker,
    year,
    ROUND((last_close / first_close - 1) * 100, 2) AS return_pct
FROM yearly
ORDER BY YEAR desc, ticker;
