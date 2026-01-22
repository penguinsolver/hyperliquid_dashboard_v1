from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import DerivedDayMetric
from typing import List
from pydantic import BaseModel
from datetime import date

router = APIRouter()

class DailyMetricResponse(BaseModel):
    date: date
    realized_pnl: float
    unrealized_pnl: float
    fees: float
    funding: float
    trade_count: int
    volume: float
    deposits: float
    withdrawals: float
    equity_start: float
    equity_end: float
    roi_percentage: float

@router.get("/{address}/metrics", response_model=List[DailyMetricResponse])
def get_daily_metrics(address: str, db: Session = Depends(get_db)):
    metrics = db.query(DerivedDayMetric).filter(
        DerivedDayMetric.address == address
    ).order_by(DerivedDayMetric.date.desc()).all()
    
    return [
        DailyMetricResponse(
            date=m.date.date(),
            realized_pnl=m.realized_pnl or 0,
            unrealized_pnl=m.unrealized_pnl or 0,
            fees=m.fees or 0,
            funding=m.funding or 0,
            trade_count=m.trade_count or 0,
            volume=m.volume or 0,
            deposits=m.deposits or 0,
            withdrawals=m.withdrawals or 0,
            equity_start=m.equity_start or 0,
            equity_end=m.equity_end or 0,
            roi_percentage=m.roi_percentage or 0
        ) for m in metrics
    ]

class LeaderboardEntry(BaseModel):
    address: str
    is_backfilled: bool
    roi: float
    pnl: float
    equity: float
    trade_count: int

@router.get("/leaderboard")
def get_leaderboard(timeframe: str = '7D', db: Session = Depends(get_db)):
    # 1. Get all active, backfilled wallets
    wallets = db.query(TrackedWallet).filter(
        TrackedWallet.status == 'active',
        TrackedWallet.is_backfilled == True
    ).all()
    
    results = []
    
    # Calculate timeframe start
    # If 7D, start = today - 7 days.
    end_date = date.today()
    start_date = end_date - timedelta(days=7) # default 7D
    
    for w in wallets:
        # Aggregation query
        # Fetch metrics within range
        metrics = db.query(DerivedDayMetric).filter(
            DerivedDayMetric.address == w.address,
            DerivedDayMetric.date >= start_date,
            DerivedDayMetric.date <= end_date
        ).order_by(DerivedDayMetric.date.asc()).all()
        
        if not metrics:
            continue
            
        # Compute Period ROI
        # Start Equity = EquityStart of first metric
        # End Equity = EquityEnd of last metric
        # Flows = Sum(Deposits, Withdrawals) in between
        
        equity_start = metrics[0].equity_start
        equity_end = metrics[-1].equity_end
        
        deposits = sum(m.deposits for m in metrics)
        withdrawals = sum(m.withdrawals for m in metrics)
        net_flow = deposits - withdrawals
        
        pnl = equity_end - equity_start - net_flow
        
        denominator = equity_start + deposits
        roi = 0.0
        if denominator > 0.1:
            roi = (pnl / denominator) * 100.0
            
        results.append(LeaderboardEntry(
            address=w.address,
            is_backfilled=True,
            roi=roi,
            pnl=pnl,
            equity=equity_end,
            trade_count=sum(m.trade_count for m in metrics)
        ))
        
    # Sort by ROI Descending
    results.sort(key=lambda x: x.roi, reverse=True)
    
    return results

from app.models import TrackedWallet
from datetime import timedelta, date
