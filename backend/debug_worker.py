import asyncio
import logging
from app.ingestion.worker import ingest_wallet_funding, ingest_wallet_ledger
from app.database import SessionLocal
from app.models import TrackedWallet

logging.basicConfig(level=logging.INFO)

async def test():
    db = SessionLocal()
    addr = "0xd83516572789f1c782c8298efce58a5600318fd7"
    wallet = db.query(TrackedWallet).filter(TrackedWallet.address == addr).first()
    
    print(f"Testing Funding for {addr} ts={wallet.last_funding_ts}")
    try:
        await ingest_wallet_funding(db, wallet)
        print("Funding Success")
    except Exception as e:
        print(f"Funding Error: {e}")
        import traceback
        traceback.print_exc()

    print(f"Testing Ledger for {addr} ts={wallet.last_ledger_ts}")
    try:
        await ingest_wallet_ledger(db, wallet)
        print("Ledger Success")
    except Exception as e:
        print(f"Ledger Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
