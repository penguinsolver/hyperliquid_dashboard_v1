from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database import get_db
from app.models import TrackedWallet, RawFill, SnapshotPosition, DerivedDayMetric, RawFunding, RawLedger
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter()

class PositionResponse(BaseModel):
    coin: str
    size: float
    entry_px: float
    unrealized_pnl: float
    leverage: dict
    timestamp: float

class FillResponse(BaseModel):
    id: str # hash
    coin: str
    side: str
    px: float
    sz: float
    time: int
    fee: float
    closed_pnl: float

class TraderStats(BaseModel):
    address: str
    equity: float
    realized_pnl_total: float
    unrealized_pnl_total: float
    roi_raw: float
    active_days: int
    win_rate: float
    last_update: str

@router.get("/{address}/positions", response_model=List[PositionResponse])
def get_positions(address: str, db: Session = Depends(get_db)):
    # Get latest snapshot timestamp for this user
    last_snap = db.query(SnapshotPosition.snapshot_time).filter(
        SnapshotPosition.address == address
    ).order_by(SnapshotPosition.snapshot_time.desc()).first()
    
    if not last_snap:
        return []
        
    # Get all positions from that timestamp
    # Note: snapshot_time is TIMESTAMP WITH TIMEZONE in DB, possibly not unique if high resolution?
    # Safest to filter by ID range or exact timestamp match
    # Let's try exact timestamp match
    positions = db.query(SnapshotPosition).filter(
        SnapshotPosition.address == address,
        SnapshotPosition.snapshot_time == last_snap.snapshot_time
    ).all()
    
    return [
        PositionResponse(
            coin=p.coin,
            size=p.szi,
            entry_px=p.entry_px,
            unrealized_pnl=p.unrealized_pnl,
            leverage=p.leverage or {},
            timestamp=p.snapshot_time.timestamp() * 1000
        ) for p in positions
    ]

@router.get("/{address}/fills", response_model=List[FillResponse])
def get_fills(address: str, limit: int = 100, db: Session = Depends(get_db)):
    fills = db.query(RawFill).filter(RawFill.address == address).order_by(desc(RawFill.time)).limit(limit).all()
    return [
        FillResponse(
            id=f.fill_hash,
            coin=f.coin,
            side=f.side,
            px=f.px,
            sz=f.sz,
            time=f.time,
            fee=f.fee,
            closed_pnl=f.closed_pnl or 0
        ) for f in fills
    ]

@router.get("/{address}/stats", response_model=TraderStats)
def get_stats(address: str, db: Session = Depends(get_db)):
    # 1. Realized PnL
    realized_pnl = db.query(func.sum(RawFill.closed_pnl)).filter(RawFill.address == address).scalar() or 0
    
    # 2. Unrealized PnL (latest snapshot)
    last_snap_time = db.query(SnapshotPosition.snapshot_time).filter(
        SnapshotPosition.address == address
    ).order_by(SnapshotPosition.snapshot_time.desc()).first()
    
    unrealized = 0
    if last_snap_time:
        unrealized = db.query(func.sum(SnapshotPosition.unrealized_pnl)).filter(
            SnapshotPosition.address == address,
            SnapshotPosition.snapshot_time == last_snap_time.snapshot_time
        ).scalar() or 0
    
    return TraderStats(
        address=address,
        equity=0.0, # Need to compute/fetch logic
        realized_pnl_total=realized_pnl,
        unrealized_pnl_total=unrealized,
        roi_raw=0.0,
        active_days=0,
        win_rate=0.0,
        last_update=str(datetime.now())
    )

from sqlalchemy import func
from datetime import datetime
