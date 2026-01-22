from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import TrackedWallet
from pydantic import BaseModel

router = APIRouter()

class WalletCreate(BaseModel):
    address: str
    is_pinned: bool = False

@router.post("/")
def add_wallet(wallet: WalletCreate, db: Session = Depends(get_db)):
    existing = db.query(TrackedWallet).filter(TrackedWallet.address == wallet.address).first()
    if existing:
        return {"message": "Wallet already tracked", "address": existing.address}
    
    new_wallet = TrackedWallet(
        address=wallet.address,
        is_pinned=wallet.is_pinned,
        status="active"
    )
    db.add(new_wallet)
    db.commit()
    db.refresh(new_wallet)
    return new_wallet

@router.get("/")
def list_wallets(db: Session = Depends(get_db)):
    return db.query(TrackedWallet).all()
