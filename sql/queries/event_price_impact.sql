SELECT
    e.event_name,
    e.category,
    i.ticker,
    p_start.trade_date AS session_at_start,
    p_end.trade_date   AS session_at_end,
    (p_end.trade_date - p_start.trade_date) AS window_days,
    ROUND((p_end.adj_close / p_start.adj_close - 1) * 100, 2) AS return_pct
FROM market_events e
JOIN instruments i
    ON i.ticker IN ('EIMI.L', 'CSPX.L', 'VWRA.L')
JOIN prices_daily p_start
    ON p_start.instrument_id = i.instrument_id
    AND p_start.trade_date = (
        SELECT MAX(trade_date) FROM prices_daily
        WHERE instrument_id = i.instrument_id AND trade_date < e.date_start
    )
JOIN prices_daily p_end
    ON p_end.instrument_id = i.instrument_id
    AND p_end.trade_date = (
        SELECT MAX(trade_date) FROM prices_daily
        WHERE instrument_id = i.instrument_id AND trade_date <= e.date_end
    )
WHERE p_start.trade_date >= e.date_start - INTERVAL '7 days'
ORDER BY e.date_start, i.ticker;