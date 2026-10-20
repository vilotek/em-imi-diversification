WITH daily_prices AS (
    SELECT
        i.ticker,
        p.trade_date,
        p.adj_close
    FROM prices_daily p
    JOIN instruments i ON i.instrument_id = p.instrument_id
    WHERE p.adj_close IS NOT NULL
      AND i.ticker IN ('EIMI.L', 'CSPX.L', 'VWRA.L')
),
drawdowns AS (
    SELECT
        ticker,
        trade_date,
        adj_close,
        MAX(adj_close) OVER (
            PARTITION BY ticker
            ORDER BY trade_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS peak_price,
        (adj_close / MAX(adj_close) OVER (
            PARTITION BY ticker
            ORDER BY trade_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) - 1) * 100 AS drawdown_pct
    FROM daily_prices
),
event_drawdowns AS (
    SELECT
        e.event_name,
        d.ticker,
        d.trade_date,
        d.drawdown_pct,
        ROW_NUMBER() OVER (
            PARTITION BY e.event_name, d.ticker
            ORDER BY d.drawdown_pct ASC 
        ) AS rn
    FROM market_events e
    JOIN drawdowns d
        ON d.trade_date BETWEEN e.date_start AND e.date_end
)
SELECT
    event_name,
    ticker,
    trade_date AS trough_date,
    ROUND(drawdown_pct::numeric, 2) AS max_drawdown_pct
FROM event_drawdowns
WHERE rn = 1
ORDER BY event_name, ticker;