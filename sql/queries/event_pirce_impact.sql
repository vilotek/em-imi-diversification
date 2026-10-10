SELECT
    e.event_name,
    e.category,
    i.ticker,
    p_start.trade_date AS session_at_start,
    p_end.trade_date   AS session_at_end,
    p_start.close_price AS price_at_start,
    p_end.close_price   AS price_at_end,
    ROUND((p_end.close_price / p_start.close_price - 1) * 100, 2) AS return_pct
FROM market_events e
JOIN instruments i
    ON i.ticker IN ('EIMI.L', 'CSPX.L', 'VWRA.L')
JOIN prices_daily p_start
    ON p_start.instrument_id = i.instrument_id
    AND p_start.trade_date = (
        SELECT MIN(trade_date) FROM prices_daily
        WHERE instrument_id = i.instrument_id AND trade_date >= e.date_start
    )
JOIN prices_daily p_end
    ON p_end.instrument_id = i.instrument_id
    AND p_end.trade_date = (
        SELECT MAX(trade_date) FROM prices_daily
        WHERE instrument_id = i.instrument_id AND trade_date <= e.date_end
    )
ORDER BY e.date_start, i.ticker;
