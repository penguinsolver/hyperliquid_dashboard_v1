from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from app.database import get_db
from app.models import TrackedWallet, RawFill, SnapshotPosition, DerivedDayMetric, RawFunding, RawLedger
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime, timedelta

router = APIRouter()

class PositionResponse(BaseModel):
    coin: str
    size: float
    entry_px: float
    unrealized_pnl: float
    leverage: dict
    timestamp: float

class FillResponse(BaseModel):
    id: str
    coin: str
    side: str
    px: float
    sz: float
    time: int
    fee: float
    closed_pnl: float

class FundingResponse(BaseModel):
    coin: str
    time: int
    usdc: float
    szi: float
    funding_rate: float

class LedgerResponse(BaseModel):
    time: int
    type: str
    amount: float
    coin: str
    hash: Optional[str] = None

class TraderStats(BaseModel):
    address: str
    equity: float
    realized_pnl_total: float
    unrealized_pnl_total: float
    roi_raw: float
    roi_adjusted: float
    active_days: int
    win_rate: float
    max_drawdown: float
    trade_count: int
    fees_total: float
    funding_total: float
    data_status: str
    last_update: str

@router.get("/{address}/positions", response_model=List[PositionResponse])
def get_positions(address: str, db: Session = Depends(get_db)):
    """Get current open positions from latest snapshot."""
    last_snap = db.query(SnapshotPosition.snapshot_time).filter(
        SnapshotPosition.address == address
    ).order_by(SnapshotPosition.snapshot_time.desc()).first()
    
    if not last_snap:
        return []
        
    positions = db.query(SnapshotPosition).filter(
        SnapshotPosition.address == address,
        SnapshotPosition.snapshot_time == last_snap.snapshot_time
    ).all()
    
    return [
        PositionResponse(
            coin=p.coin,
            size=p.szi,
            entry_px=p.entry_px,
            unrealized_pnl=p.unrealized_pnl or 0,
            leverage=p.leverage or {},
            timestamp=p.snapshot_time.timestamp() * 1000
        ) for p in positions
    ]

@router.get("/{address}/fills", response_model=List[FillResponse])
def get_fills(address: str, limit: int = Query(100, le=500), db: Session = Depends(get_db)):
    """Get recent fills history."""
    fills = db.query(RawFill).filter(
        RawFill.address == address
    ).order_by(desc(RawFill.time)).limit(limit).all()
    
    return [
        FillResponse(
            id=f.fill_hash,
            coin=f.coin,
            side=f.side,
            px=f.px,
            sz=f.sz,
            time=f.time,
            fee=f.fee or 0,
            closed_pnl=f.closed_pnl or 0
        ) for f in fills
    ]

@router.get("/{address}/funding", response_model=List[FundingResponse])
def get_funding(address: str, limit: int = Query(50, le=500), db: Session = Depends(get_db)):
    """Get funding payment history."""
    funding = db.query(RawFunding).filter(
        RawFunding.address == address
    ).order_by(desc(RawFunding.time)).limit(limit).all()
    
    return [
        FundingResponse(
            coin=f.coin,
            time=f.time,
            usdc=f.usdc or 0,
            szi=f.szi or 0,
            funding_rate=f.funding_rate or 0
        ) for f in funding
    ]

@router.get("/{address}/ledger", response_model=List[LedgerResponse])
def get_ledger(address: str, limit: int = Query(50, le=500), db: Session = Depends(get_db)):
    """Get deposits/withdrawals history."""
    ledger = db.query(RawLedger).filter(
        RawLedger.address == address
    ).order_by(desc(RawLedger.time)).limit(limit).all()
    
    return [
        LedgerResponse(
            time=l.time,
            type=l.type,
            amount=l.amount or 0,
            coin=l.coin or 'USDC',
            hash=l.hash
        ) for l in ledger
    ]

@router.get("/{address}/stats", response_model=TraderStats)
def get_stats(
    address: str, 
    timeframe: str = Query('7D', regex='^(7D|30D|90D|ALL)$'),
    db: Session = Depends(get_db)
):
    """Get aggregated trader stats for a timeframe."""
    # Get wallet status
    wallet = db.query(TrackedWallet).filter(TrackedWallet.address == address).first()
    
    # Determine data status
    data_status = 'unknown'
    if wallet:
        if wallet.is_backfilled:
            data_status = 'ok'
        elif wallet.status == 'active':
            data_status = 'backfilling'
        else:
            data_status = 'error'
    
    # Calculate timeframe
    days_map = {'7D': 7, '30D': 30, '90D': 90, 'ALL': 365 * 5}
    days = days_map.get(timeframe, 7)
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=days)
    
    # Fetch metrics
    metrics = db.query(DerivedDayMetric).filter(
        DerivedDayMetric.address == address,
        DerivedDayMetric.date >= start_date,
        DerivedDayMetric.date <= end_date
    ).order_by(DerivedDayMetric.date.asc()).all()
    
    if not metrics:
        return TraderStats(
            address=address,
            equity=0,
            realized_pnl_total=0,
            unrealized_pnl_total=0,
            roi_raw=0,
            roi_adjusted=0,
            active_days=0,
            win_rate=0,
            max_drawdown=0,
            trade_count=0,
            fees_total=0,
            funding_total=0,
            data_status=data_status,
            last_update=str(datetime.now())
        )
    
    # Aggregate stats
    active_days = len(metrics)
    realized_pnl = sum(m.realized_pnl or 0 for m in metrics)
    unrealized_pnl = metrics[-1].unrealized_pnl or 0
    fees = sum(m.fees or 0 for m in metrics)
    funding = sum(m.funding or 0 for m in metrics)
    trade_count = sum(m.trade_count or 0 for m in metrics)
    
    equity_start = metrics[0].equity_start or 0
    equity_end = metrics[-1].equity_end or 0
    
    deposits = sum(m.deposits or 0 for m in metrics)
    withdrawals = sum(m.withdrawals or 0 for m in metrics)
    net_flow = deposits - withdrawals
    
    total_pnl = equity_end - equity_start - net_flow
    
    # ROI
    roi_raw = (total_pnl / equity_start * 100) if equity_start > 0.1 else 0
    roi_adjusted = (total_pnl / (equity_start + deposits) * 100) if (equity_start + deposits) > 0.1 else 0
    
    # Win rate
    daily_pnls = [(m.realized_pnl or 0) + (m.funding or 0) - (m.fees or 0) for m in metrics]
    positive_days = sum(1 for p in daily_pnls if p > 0)
    win_rate = (positive_days / active_days * 100) if active_days > 0 else 0
    
    # Max drawdown
    peak = 0
    max_dd = 0
    for m in metrics:
        eq = m.equity_end or 0
        peak = max(peak, eq)
        if peak > 0:
            dd = ((peak - eq) / peak) * 100
            max_dd = max(max_dd, dd)
    
    return TraderStats(
        address=address,
        equity=equity_end,
        realized_pnl_total=realized_pnl,
        unrealized_pnl_total=unrealized_pnl,
        roi_raw=roi_raw,
        roi_adjusted=roi_adjusted,
        active_days=active_days,
        win_rate=win_rate,
        max_drawdown=max_dd,
        trade_count=trade_count,
        fees_total=fees,
        funding_total=funding,
        data_status=data_status,
        last_update=str(wallet.last_seen_time if wallet and wallet.last_seen_time else datetime.now())
    )
