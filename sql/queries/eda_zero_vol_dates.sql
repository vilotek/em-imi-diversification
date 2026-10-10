SELECT
    i.ticker,
    COUNT(*) AS zero_vol_days,
    MIN(p.trade_date) AS first_zero,
    MAX(p.trade_date) AS last_zero
FROM prices_daily p
JOIN instruments i ON i.instrument_id = p.instrument_id
WHERE p.volume = 0
GROUP BY i.ticker
ORDER BY i.ticker;
