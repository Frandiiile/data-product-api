from __future__ import annotations

from dataclasses import dataclass
import pandas as pd
import requests
from sqlalchemy import create_engine, text

DATABASE_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/dataprod"

@dataclass(frozen=True)
class Ticker:
    symbol: str
    name: str | None
    currency: str = "USD"
    exchange: str | None = "US"

TICKERS = [
    Ticker("AAPL", "Apple Inc."),
    Ticker("MSFT", "Microsoft"),
    Ticker("AMZN", "Amazon"),
    Ticker("GOOGL", "Alphabet"),
    Ticker("META", "Meta Platforms"),
    Ticker("NVDA", "NVIDIA"),
    Ticker("TSLA", "Tesla"),
    Ticker("BRK-B", "Berkshire Hathaway (B)"),
    Ticker("JPM", "JPMorgan Chase"),
    Ticker("AVGO", "Broadcom"),
    Ticker("AMD", "AMD"),
    Ticker("SPY", "S&P 500 ETF"),
    Ticker("QQQ", "Nasdaq 100 ETF"),
    Ticker("DIA", "Dow Jones ETF"),
    Ticker("IWM", "Russell 2000 ETF"),
    Ticker("TLT", "20+ Year Treasury ETF"),
    Ticker("IEF", "7-10 Year Treasury ETF"),
    Ticker("GLD", "Gold ETF"),
    Ticker("USO", "Oil ETF"),
    Ticker("VXX", "Volatility ETN"),
]

def stooq_url(symbol: str) -> str:
    # stooq daily prices for US: symbol.us (lowercase)
    return f"https://stooq.com/q/d/l/?s={symbol.lower()}.us&i=d"

def fetch_prices(symbol: str) -> pd.DataFrame:
    r = requests.get(stooq_url(symbol), timeout=30)
    r.raise_for_status()
    df = pd.read_csv(pd.io.common.StringIO(r.text))
    # expected: Date, Open, High, Low, Close, Volume
    return df.dropna(subset=["Date"])

def build_dim_date(df: pd.DataFrame) -> pd.DataFrame:
    d = pd.to_datetime(df["Date"]).dt.date
    out = pd.DataFrame({"full_date": d}).drop_duplicates()
    out["year"] = pd.to_datetime(out["full_date"]).dt.year
    out["month"] = pd.to_datetime(out["full_date"]).dt.month
    out["day"] = pd.to_datetime(out["full_date"]).dt.day
    out["quarter"] = ((out["month"] - 1) // 3) + 1
    out["day_of_week"] = pd.to_datetime(out["full_date"]).dt.dayofweek + 1
    out["date_id"] = (out["year"] * 10000 + out["month"] * 100 + out["day"]).astype(int)
    return out[["date_id", "full_date", "year", "quarter", "month", "day", "day_of_week"]]

def upsert_dim_ticker(engine, t: Ticker) -> int:
    with engine.begin() as conn:
        conn.execute(
            text("""
            INSERT INTO dim_ticker(symbol, name, currency, exchange)
            VALUES (:symbol, :name, :currency, :exchange)
            ON CONFLICT(symbol) DO UPDATE SET
              name = EXCLUDED.name,
              currency = EXCLUDED.currency,
              exchange = EXCLUDED.exchange
            """),
            {"symbol": t.symbol, "name": t.name, "currency": t.currency, "exchange": t.exchange},
        )
        return int(conn.execute(
            text("SELECT ticker_id FROM dim_ticker WHERE symbol=:symbol"),
            {"symbol": t.symbol},
        ).scalar_one())

def upsert_dim_date(engine, dim_date: pd.DataFrame) -> None:
    rows = dim_date.to_dict(orient="records")
    with engine.begin() as conn:
        conn.execute(
            text("""
            INSERT INTO dim_date(date_id, full_date, year, quarter, month, day, day_of_week)
            VALUES (:date_id, :full_date, :year, :quarter, :month, :day, :day_of_week)
            ON CONFLICT(date_id) DO NOTHING
            """),
            rows,
        )

def upsert_fact_prices(engine, ticker_id: int, df: pd.DataFrame, source: str = "stooq") -> None:
    df = df.rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"})
    df["full_date"] = pd.to_datetime(df["Date"]).dt.date
    y = pd.to_datetime(df["full_date"]).dt.year
    m = pd.to_datetime(df["full_date"]).dt.month
    dd = pd.to_datetime(df["full_date"]).dt.day
    df["date_id"] = (y * 10000 + m * 100 + dd).astype(int)

    fact = df[["date_id", "open", "high", "low", "close", "volume"]].copy()
    fact["ticker_id"] = ticker_id
    fact["source"] = source

    rows = fact.to_dict(orient="records")
    with engine.begin() as conn:
        conn.execute(
            text("""
            INSERT INTO fact_daily_price(date_id, ticker_id, open, high, low, close, volume, source)
            VALUES (:date_id, :ticker_id, :open, :high, :low, :close, :volume, :source)
            ON CONFLICT(date_id, ticker_id) DO UPDATE SET
              open = EXCLUDED.open,
              high = EXCLUDED.high,
              low = EXCLUDED.low,
              close = EXCLUDED.close,
              volume = EXCLUDED.volume,
              source = EXCLUDED.source,
              ingested_at = now()
            """),
            rows,
        )

def run() -> None:
    engine = create_engine(DATABASE_URL)

    for t in TICKERS:
        try:
            print(f"Loading {t.symbol} ...")
            ticker_id = upsert_dim_ticker(engine, t)
            raw = fetch_prices(t.symbol)
            upsert_dim_date(engine, build_dim_date(raw))
            upsert_fact_prices(engine, ticker_id, raw)
        except Exception as e:
            print(f"⚠️ Skip {t.symbol}: {e}")

    print("✅ Loaded into Postgres DW tables.")

if __name__ == "__main__":
    run()