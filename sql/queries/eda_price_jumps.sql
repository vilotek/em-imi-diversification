-- Dzienne zwroty logarytmiczne większe niż 15% co do wartości bezwzględnej
-- -- albo błąd danych, albo naprawdę duże wydarzenie rynkowe (warto sprawdzić ręcznie).
SELECT
    i.ticker,
    v.trade_date,
    ROUND(v.log_return::numeric, 4) AS log_return
FROM v_returns_daily v
JOIN instruments i ON i.instrument_id = v.instrument_id
WHERE ABS(v.log_return) > 0.15
ORDER BY ABS(v.log_return) DESC;
