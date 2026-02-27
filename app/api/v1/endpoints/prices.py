from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
import pandas as pd
import numpy as np

from app.api.deps import get_current_user, get_db
from app.services.prices_service import compute_returns, add_sma, add_volatility, performance_metrics

router = APIRouter(prefix="/datasets", tags=["datasets"])

def get_ticker_id(db: Session, symbol: str) -> int:
    tid = db.execute(
        text("SELECT ticker_id FROM dim_ticker WHERE symbol=:s"),
        {"s": symbol.upper()},
    ).scalar()
    if tid is None:
        raise HTTPException(status_code=404, detail="Unknown ticker")
    return int(tid)

def load_prices_df(db: Session, tid: int, start: str | None, end: str | None, limit: int, offset: int) -> pd.DataFrame:
    where = ["f.ticker_id = :tid"]
    params = {"tid": tid, "limit": limit, "offset": offset}

    if start:
        where.append("d.full_date >= :start")
        params["start"] = start
    if end:
        where.append("d.full_date <= :end")
        params["end"] = end

    q = f"""
    SELECT d.full_date AS date, f.open, f.high, f.low, f.close, f.volume
    FROM fact_daily_price f
    JOIN dim_date d ON d.date_id = f.date_id
    WHERE {" AND ".join(where)}
    ORDER BY d.full_date ASC
    LIMIT :limit OFFSET :offset
    """
    rows = db.execute(text(q), params).mappings().all()
    return pd.DataFrame(rows)

@router.get("/prices")
def get_prices(
    ticker: str = Query(..., min_length=1, example="AAPL"),
    start: str | None = Query(None, example="2023-01-01"),
    end: str | None = Query(None, example="2023-12-31"),
    limit: int = Query(500, ge=1, le=5000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tid = get_ticker_id(db, ticker)
    df = load_prices_df(db, tid, start, end, limit, offset)
    return {"ticker": ticker.upper(), "count": int(df.shape[0]), "data": df.to_dict(orient="records")}

@router.get("/prices/returns")
def get_returns(
    ticker: str = Query(..., example="AAPL"),
    start: str | None = Query(None),
    end: str | None = Query(None),
    limit: int = Query(2000, ge=1, le=10000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tid = get_ticker_id(db, ticker)
    df = load_prices_df(db, tid, start, end, limit, offset)
    if df.empty:
        return {"ticker": ticker.upper(), "count": 0, "data": []}

    df = df.sort_values("date")
    df["pct_change"] = df["close"].pct_change() * 100.0
    df["log_return"] = np.log(df["close"] / df["close"].shift(1))
    out = df[["date", "close", "pct_change", "log_return"]]
    out = out.replace({np.nan: None})
    return {"ticker": ticker.upper(), "count": int(out.shape[0]), "data": out.to_dict(orient="records")}

@router.get("/prices/indicators")
def get_indicators(
    ticker: str = Query(..., example="AAPL"),
    start: str | None = Query(None),
    end: str | None = Query(None),
    sma: str = Query("20,50", description="comma-separated windows, e.g. 20,50"),
    vol: int = Query(20, ge=2, le=252),
    limit: int = Query(5000, ge=1, le=20000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tid = get_ticker_id(db, ticker)
    df = load_prices_df(db, tid, start, end, limit, offset)
    if df.empty:
        return {"ticker": ticker.upper(), "count": 0, "data": []}

    windows = [int(x.strip()) for x in sma.split(",") if x.strip().isdigit()]
    df = df.sort_values("date").reset_index(drop=True)
    df["pct_change"] = df["close"].pct_change() * 100.0

    for w in windows:
        df[f"sma_{w}"] = df["close"].rolling(window=w).mean()

    df[f"vol_{vol}"] = df["pct_change"].rolling(window=vol).std()

    cols = ["date", "close", "pct_change"] + [f"sma_{w}" for w in windows] + [f"vol_{vol}"]
    out = df[cols]
    return {"ticker": ticker.upper(), "count": int(out.shape[0]), "data": out.to_dict(orient="records")}

@router.get("/prices/performance")
def get_performance(
    ticker: str = Query(..., example="AAPL"),
    start: str | None = Query(None),
    end: str | None = Query(None),
    limit: int = Query(20000, ge=10, le=50000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tid = get_ticker_id(db, ticker)
    df = load_prices_df(db, tid, start, end, limit, offset)
    if df.empty:
        return {"ticker": ticker.upper(), "metrics": performance_metrics(df), "points": []}

    df = df.sort_values("date").reset_index(drop=True)
    metrics = performance_metrics(df)

    # optional series for visualization (cumulative)
    df["cumulative_return_pct"] = (df["close"] / df["close"].iloc[0] - 1.0) * 100.0
    running_max = df["close"].cummax()
    df["drawdown_pct"] = (df["close"] / running_max - 1.0) * 100.0

    points = df[["date", "close", "cumulative_return_pct", "drawdown_pct"]]
    return {"ticker": ticker.upper(), "metrics": metrics, "points": points.to_dict(orient="records")}