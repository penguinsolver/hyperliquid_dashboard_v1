from app.database import SessionLocal
from app.models import TrackedWallet, RawFill, SnapshotPosition, RawFunding, RawLedger
from sqlalchemy import func

def verify():
    db = SessionLocal()
    try:
        wallet = db.query(TrackedWallet).first()
        fills = db.query(RawFill).count()
        snaps = db.query(SnapshotPosition).count()
        
        print("VERIFICATION_RESULTS")
        print(f"Wallet: {wallet.address if wallet else 'None'}")
        print(f"Fills_Count: {fills}")
        print(f"Snapshots_Count: {snaps}")
        print(f"Last_Fills_TS: {wallet.last_fills_ts if wallet else 0}")
        print(f"Last_State_TS: {wallet.last_state_ts if wallet else 0}")
    finally:
        db.close()

if __name__ == "__main__":
    verify()
