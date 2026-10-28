WITH windows AS (
    SELECT 'Common (2019+)' AS window_name, '2019-07-23'::date AS start_date
    UNION ALL
    SELECT 'Long (2014+)', '2014-05-30'::date
)
SELECT
    w.window_name,
    i.ticker,
    p.trade_date,
    p.adj_close
FROM prices_daily p
JOIN instruments i ON i.instrument_id = p.instrument_id
JOIN windows w ON p.trade_date >= w.start_date
WHERE i.ticker IN ('EIMI.L', 'CSPX.L', 'VWRA.L')
  AND p.adj_close IS NOT NULL
ORDER BY w.window_name, i.ticker, p.trade_date;