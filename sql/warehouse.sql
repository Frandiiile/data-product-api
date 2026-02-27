-- 1) Dimensions
CREATE TABLE IF NOT EXISTS dim_date (
  date_id      INT PRIMARY KEY,          -- e.g. 20260227
  full_date    DATE NOT NULL UNIQUE,
  year         INT NOT NULL,
  quarter      INT NOT NULL,
  month        INT NOT NULL,
  day          INT NOT NULL,
  day_of_week  INT NOT NULL               -- 1=Mon ... 7=Sun
);

CREATE TABLE IF NOT EXISTS dim_ticker (
  ticker_id    SERIAL PRIMARY KEY,
  symbol       TEXT NOT NULL UNIQUE,      -- e.g. AAPL
  name         TEXT,
  currency     TEXT NOT NULL,             -- e.g. USD
  exchange     TEXT                        -- optional
);

-- 2) Facts
CREATE TABLE IF NOT EXISTS fact_daily_price (
  date_id     INT NOT NULL REFERENCES dim_date(date_id),
  ticker_id   INT NOT NULL REFERENCES dim_ticker(ticker_id),
  open        NUMERIC(18,6),
  high        NUMERIC(18,6),
  low         NUMERIC(18,6),
  close       NUMERIC(18,6),
  volume      BIGINT,
  source      TEXT NOT NULL,              -- stooq, etc.
  ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (date_id, ticker_id)
);

CREATE INDEX IF NOT EXISTS idx_fact_price_ticker_date
ON fact_daily_price (ticker_id, date_id);