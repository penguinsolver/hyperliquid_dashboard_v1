from app.database import SessionLocal
from app.services.metrics_service import update_all_metrics
from app.models import TrackedWallet
import logging

logging.basicConfig(level=logging.INFO)

def run():
    db = SessionLocal()
    try:
        wallet = db.query(TrackedWallet).filter(TrackedWallet.address == "0xd83516572789f1c782c8298efce58a5600318fd7").first()
        if wallet:
            print(f"Updating metrics for {wallet.address}")
            update_all_metrics(db, wallet.address)
            print("Done")
        else:
            print("Wallet not found")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    run()
