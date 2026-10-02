-- Pełne dane cenowe wraz z tickerem -- baza pod dalsze przekształcenia w pandas
SELECT
    i.ticker,
    p.instrument_id,
    p.trade_date,
    p.open_price,
    p.high_price,
    p.low_price,
    p.close_price,
    p.adj_close,
    p.volume
FROM prices_daily p
JOIN instruments i ON i.instrument_id = p.instrument_id
ORDER BY p.trade_date, i.ticker;
