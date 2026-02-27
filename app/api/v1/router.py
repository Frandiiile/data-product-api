from fastapi import APIRouter
from app.api.v1.endpoints import auth, datasets, prices, tickers

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(datasets.router)
api_router.include_router(prices.router)
api_router.include_router(tickers.router)