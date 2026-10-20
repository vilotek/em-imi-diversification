WITH daily_prices AS (
    SELECT
        i.ticker,
        p.trade_date,
        p.adj_close
    FROM prices_daily p
    JOIN instruments i ON i.instrument_id = p.instrument_id
    WHERE p.adj_close IS NOT NULL
),
running_peaks AS (
    SELECT
        ticker,
        trade_date,
        adj_close,
        MAX(adj_close) OVER (
            PARTITION BY ticker
            ORDER BY trade_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS peak_price
    FROM daily_prices
)
SELECT
    ticker,
    trade_date,
    adj_close,
    ROUND(peak_price, 2) AS peak_price,
    ROUND(((adj_close / peak_price - 1) * 100)::numeric, 2) AS drawdown_pct
FROM running_peaks
ORDER BY ticker, trade_date;