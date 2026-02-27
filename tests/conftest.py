import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.main import app

# IMPORTANT: override get_db dependency
from app.api import deps as deps_module
from sqlalchemy.pool import StaticPool


@pytest.fixture()
def db_session():
    engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
    SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    # Minimal schema for tests (compatible with our SQL queries)
    with engine.begin() as conn:
        conn.execute(text("""
        CREATE TABLE dim_ticker (
          ticker_id INTEGER PRIMARY KEY AUTOINCREMENT,
          symbol TEXT UNIQUE NOT NULL,
          name TEXT,
          currency TEXT,
          exchange TEXT
        );
        """))
        conn.execute(text("""
        CREATE TABLE dim_date (
          date_id INTEGER PRIMARY KEY,
          full_date DATE UNIQUE NOT NULL,
          year INTEGER, quarter INTEGER, month INTEGER, day INTEGER, day_of_week INTEGER
        );
        """))
        conn.execute(text("""
        CREATE TABLE fact_daily_price (
          date_id INTEGER NOT NULL,
          ticker_id INTEGER NOT NULL,
          open REAL, high REAL, low REAL, close REAL, volume INTEGER,
          source TEXT NOT NULL,
          ingested_at TEXT,
          PRIMARY KEY(date_id, ticker_id)
        );
        """))

        # Seed minimal data
        conn.execute(text("INSERT INTO dim_ticker(symbol,name,currency,exchange) VALUES ('AAPL','Apple','USD','US');"))
        conn.execute(text("INSERT INTO dim_ticker(symbol,name,currency,exchange) VALUES ('SPY','S&P 500 ETF','USD','US');"))

        conn.execute(text("INSERT INTO dim_date(date_id, full_date, year, quarter, month, day, day_of_week) VALUES (20240101,'2024-01-01',2024,1,1,1,1);"))
        conn.execute(text("INSERT INTO dim_date(date_id, full_date, year, quarter, month, day, day_of_week) VALUES (20240102,'2024-01-02',2024,1,1,2,2);"))

        # ticker_id depends on insert order in sqlite; fetch ids robustly
        aapl_id = conn.execute(text("SELECT ticker_id FROM dim_ticker WHERE symbol='AAPL'")).scalar_one()
        conn.execute(text("""
          INSERT INTO fact_daily_price(date_id,ticker_id,open,high,low,close,volume,source,ingested_at)
          VALUES (20240101,:tid,100,101,99,100,1000,'test','now'),
                 (20240102,:tid,100,103,98,102,1100,'test','now');
        """), {"tid": aapl_id})

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[deps_module.get_db] = override_get_db
    return TestClient(app)