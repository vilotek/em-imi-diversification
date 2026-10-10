WITH ranked AS (
    SELECT
        i.ticker,
        v.trade_date,
        ROUND(v.log_return::numeric, 4) AS log_return,
        ROUND((ABS(v.log_return) * 100)::numeric, 2) AS abs_move_pct,
        ROW_NUMBER() OVER (
            PARTITION BY i.ticker
            ORDER BY ABS(v.log_return) DESC
        ) AS rank
    FROM v_returns_daily v
    JOIN instruments i ON i.instrument_id = v.instrument_id
    WHERE v.log_return IS NOT NULL
)
SELECT ticker, trade_date, log_return, abs_move_pct, rank
FROM ranked
WHERE rank <= 5
ORDER BY ticker, rank;
