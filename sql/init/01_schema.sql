

CREATE TABLE instruments (
    instrument_id       SERIAL PRIMARY KEY,
    ticker              VARCHAR(15) NOT NULL UNIQUE,
    name                VARCHAR(120) NOT NULL,
    isin                VARCHAR(12),
    asset_class         VARCHAR(30) NOT NULL,   
    currency            CHAR(3) NOT NULL,
    distribution_policy VARCHAR(20),             
    inception_date      DATE
);

CREATE TABLE prices_daily (
    price_id       BIGSERIAL PRIMARY KEY,
    instrument_id  INT NOT NULL REFERENCES instruments(instrument_id),
    trade_date     DATE NOT NULL,
    open_price     NUMERIC(14,4),
    high_price     NUMERIC(14,4),
    low_price      NUMERIC(14,4),
    close_price    NUMERIC(14,4) NOT NULL,
    adj_close      NUMERIC(14,4) NOT NULL,
    volume         BIGINT,
    CONSTRAINT uq_instrument_date UNIQUE (instrument_id, trade_date)
);

CREATE INDEX idx_prices_instrument_date ON prices_daily (instrument_id, trade_date);

CREATE TABLE macro_indicators (
    indicator_id   BIGSERIAL PRIMARY KEY,
    indicator_code VARCHAR(30) NOT NULL,  
    obs_date       DATE NOT NULL,
    value          NUMERIC(14,6),
    CONSTRAINT uq_indicator_date UNIQUE (indicator_code, obs_date)
);

CREATE INDEX idx_macro_code_date ON macro_indicators (indicator_code, obs_date);

CREATE TABLE index_composition (
    comp_id        BIGSERIAL PRIMARY KEY,
    instrument_id  INT NOT NULL REFERENCES instruments(instrument_id),
    snapshot_date  DATE NOT NULL,
    country        VARCHAR(60) NOT NULL,
    weight_pct     NUMERIC(6,3) NOT NULL,
    sector         VARCHAR(60),
    source         VARCHAR(60) DEFAULT 'iShares factsheet',
    CONSTRAINT uq_comp UNIQUE (instrument_id, snapshot_date, country, sector)
);

CREATE TABLE market_events (
    event_id     SERIAL PRIMARY KEY,
    event_name   VARCHAR(120) NOT NULL UNIQUE,
    category     VARCHAR(40),
    date_start   DATE NOT NULL,
    date_end     DATE,
    description  TEXT
);

CREATE INDEX idx_events_dates ON market_events (date_start, date_end);


CREATE VIEW v_returns_daily AS
SELECT
    instrument_id,
    trade_date,
    adj_close,
    LN(adj_close / LAG(adj_close) OVER (
        PARTITION BY instrument_id ORDER BY trade_date
    )) AS log_return
FROM prices_daily;


INSERT INTO instruments (ticker, name, isin, asset_class, currency, distribution_policy, inception_date) VALUES
    ('EIMI.L', 'iShares Core MSCI EM IMI UCITS ETF', 'IE00BKM4GZ66', 'equity_etf', 'USD', 'accumulating', '2014-05-30'),
    ('CSPX.L', 'iShares Core S&P 500 UCITS ETF',      'IE00B5BMR087', 'equity_etf', 'USD', 'accumulating', '2010-05-19'),
    ('VWRA.L', 'Vanguard FTSE All-World UCITS ETF',   'IE00BK5BQT80', 'equity_etf', 'USD', 'accumulating', '2019-07-23');