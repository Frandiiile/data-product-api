from __future__ import annotations
from dataclasses import dataclass
import pandas as pd

@dataclass(frozen=True)
class PriceQuery:
    ticker: str
    start: str | None
    end: str | None
    limit: int
    offset: int

def compute_returns(df: pd.DataFrame) -> pd.DataFrame:
    # expects columns: date, close
    df = df.sort_values("date").reset_index(drop=True)
    df["pct_change"] = df["close"].pct_change() * 100.0
    df["log_return"] = (df["close"] / df["close"].shift(1)).apply(lambda x: None if pd.isna(x) else float(pd.np.log(x)))
    return df

def add_sma(df: pd.DataFrame, windows: list[int]) -> pd.DataFrame:
    df = df.sort_values("date").reset_index(drop=True)
    for w in windows:
        df[f"sma_{w}"] = df["close"].rolling(window=w).mean()
    return df

def add_volatility(df: pd.DataFrame, window: int) -> pd.DataFrame:
    # daily volatility on returns (std) * sqrt(252) optional; here raw std(%)
    df = df.sort_values("date").reset_index(drop=True)
    if "pct_change" not in df.columns:
        df["pct_change"] = df["close"].pct_change() * 100.0
    df[f"vol_{window}"] = df["pct_change"].rolling(window=window).std()
    return df

def performance_metrics(df: pd.DataFrame) -> dict:
    df = df.sort_values("date").reset_index(drop=True)
    if df.empty:
        return {"cumulative_return_pct": None, "max_drawdown_pct": None}

    start = df["close"].iloc[0]
    end = df["close"].iloc[-1]
    cumulative = (end / start - 1.0) * 100.0

    # drawdown
    running_max = df["close"].cummax()
    drawdown = (df["close"] / running_max - 1.0) * 100.0
    max_dd = float(drawdown.min())

    return {
        "cumulative_return_pct": float(cumulative),
        "max_drawdown_pct": max_dd,
        "start_close": float(start),
        "end_close": float(end),
    }