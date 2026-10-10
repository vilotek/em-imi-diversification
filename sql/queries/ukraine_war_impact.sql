WITH ranked AS (
    SELECT
        i.ticker,
        r.trade_date,
        ROUND(r.log_return::numeric, 4) AS log_return,
        ROUND((ABS(r.log_return) * 100)::numeric, 2) AS abs_move_pct,
        ROW_NUMBER() OVER (
            PARTITION BY i.ticker
            ORDER BY ABS(r.log_return) DESC
        ) AS rank
    FROM v_returns_daily r
    JOIN instruments i ON i.instrument_id = r.instrument_id
    WHERE r.log_return IS NOT NULL
      AND r.trade_date BETWEEN (
              SELECT date_start FROM market_events
              WHERE event_name = 'Russia''s Invasion of Ukraine'
          ) AND (
              SELECT date_end FROM market_events
              WHERE event_name = 'Russia''s Invasion of Ukraine'
          )
)
SELECT ticker, trade_date, log_return, abs_move_pct, rank
FROM ranked
WHERE rank <= 5
ORDER BY ticker, rank;