from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import TrackedWallet
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class WalletCreate(BaseModel):
    address: str
    is_pinned: bool = False

class WalletUpdate(BaseModel):
    is_pinned: Optional[bool] = None
    status: Optional[str] = None

class WalletResponse(BaseModel):
    address: str
    is_pinned: bool
    status: str
    is_backfilled: bool
    first_seen_time: Optional[str] = None
    last_seen_time: Optional[str] = None

    class Config:
        from_attributes = True

@router.post("/")
def add_wallet(wallet: WalletCreate, db: Session = Depends(get_db)):
    """Add a new wallet to track."""
    # Normalize address
    address = wallet.address.lower().strip()
    
    # Validate format
    if not address.startswith('0x') or len(address) != 42:
        raise HTTPException(status_code=400, detail="Invalid address format")
    
    existing = db.query(TrackedWallet).filter(TrackedWallet.address == address).first()
    if existing:
        return {"message": "Wallet already tracked", "address": existing.address}
    
    new_wallet = TrackedWallet(
        address=address,
        is_pinned=wallet.is_pinned,
        status="active"
    )
    db.add(new_wallet)
    db.commit()
    db.refresh(new_wallet)
    return new_wallet

@router.get("/")
def list_wallets(db: Session = Depends(get_db)):
    """List all tracked wallets."""
    wallets = db.query(TrackedWallet).all()
    return [
        {
            "address": w.address,
            "is_pinned": w.is_pinned,
            "status": w.status,
            "is_backfilled": w.is_backfilled,
            "first_seen_time": str(w.first_seen_time) if w.first_seen_time else None,
            "last_seen_time": str(w.last_seen_time) if w.last_seen_time else None
        }
        for w in wallets
    ]

@router.get("/{address}")
def get_wallet(address: str, db: Session = Depends(get_db)):
    """Get a specific wallet."""
    wallet = db.query(TrackedWallet).filter(TrackedWallet.address == address.lower()).first()
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    return wallet

@router.patch("/{address}/pin")
def update_wallet_pin(address: str, update: WalletUpdate, db: Session = Depends(get_db)):
    """Update wallet pin status."""
    wallet = db.query(TrackedWallet).filter(TrackedWallet.address == address.lower()).first()
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    if update.is_pinned is not None:
        wallet.is_pinned = update.is_pinned
    
    db.commit()
    db.refresh(wallet)
    return {"message": "Updated", "is_pinned": wallet.is_pinned}

@router.delete("/{address}")
def delete_wallet(address: str, db: Session = Depends(get_db)):
    """Remove a wallet from tracking."""
    wallet = db.query(TrackedWallet).filter(TrackedWallet.address == address.lower()).first()
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    db.delete(wallet)
    db.commit()
    return {"message": "Wallet removed", "address": address}
