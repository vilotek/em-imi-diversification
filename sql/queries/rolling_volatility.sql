WITH daily_returns AS (
    SELECT
        i.ticker,
        r.trade_date,
        r.log_return
    FROM v_returns_daily r
    JOIN instruments i ON i.instrument_id = r.instrument_id
    WHERE r.log_return IS NOT NULL
),
rolling AS (
    SELECT
        ticker,
        trade_date,
        STDDEV_SAMP(log_return) OVER (
            PARTITION BY ticker
            ORDER BY trade_date
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) * SQRT(252) * 100 AS vol_30d_pct
    FROM daily_returns
)
SELECT ticker, trade_date, vol_30d_pct
FROM rolling
WHERE vol_30d_pct IS NOT NULL
ORDER BY ticker, trade_date;