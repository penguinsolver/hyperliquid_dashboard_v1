from fastapi import FastAPI
from app.api import wallets, trader, metrics

app = FastAPI(title="Hyperliquid Trader Discovery Dashboard")

app.include_router(wallets.router, prefix="/wallets", tags=["wallets"])
app.include_router(trader.router, prefix="/trader", tags=["trader"])
app.include_router(metrics.router, prefix="/metrics", tags=["metrics"])

@app.get("/")
def read_root():
    return {"message": "Hyperliquid Dashboard API is running"}
