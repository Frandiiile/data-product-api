from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.api.deps import get_current_user, get_db

router = APIRouter(prefix="/datasets", tags=["datasets"])

@router.get("/tickers")
def list_tickers(
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        text("SELECT symbol, name, currency, exchange FROM dim_ticker ORDER BY symbol")
    ).mappings().all()
    return {"count": len(rows), "tickers": list(rows)}