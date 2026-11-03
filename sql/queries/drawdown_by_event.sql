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
        ) AS all_time_peak
    FROM daily_prices
),
event_drawdowns AS (
    SELECT
        e.event_name,
        d.ticker,
        d.trade_date,
        d.adj_close,

        (d.adj_close / d.all_time_peak - 1) * 100 AS dd_from_ath,

        MAX(d.adj_close) OVER (
            PARTITION BY e.event_name, d.ticker
            ORDER BY d.trade_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS peak_in_window,
        (d.adj_close / MAX(d.adj_close) OVER (
            PARTITION BY e.event_name, d.ticker
            ORDER BY d.trade_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) - 1) * 100 AS dd_in_window
    FROM market_events e
    JOIN drawdowns d
        ON d.trade_date BETWEEN e.date_start AND e.date_end
)
SELECT
    event_name,
    ticker,
    ROUND(MIN(dd_from_ath)::numeric, 2)    AS max_dd_from_ath_pct,
    ROUND(MIN(dd_in_window)::numeric, 2)   AS max_dd_in_window_pct
FROM event_drawdowns
GROUP BY event_name, ticker
ORDER BY event_name, ticker;