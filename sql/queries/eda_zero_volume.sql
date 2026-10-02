-- Dni z zerowym wolumenem -- błąd danych czy naprawdę brak obrotu?
SELECT i.ticker, p.trade_date, p.close_price, p.volume
FROM prices_daily p
JOIN instruments i ON i.instrument_id = p.instrument_id
WHERE p.volume = 0
ORDER BY i.ticker, p.trade_date;
