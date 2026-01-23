from fastapi import APIRouter, Depends, Query, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import DerivedDayMetric, TrackedWallet, LeaderboardEntry as DbLeaderboardEntry
from app.services.discovery_service import get_discovery_service, DiscoveryService
from typing import List, Optional
from pydantic import BaseModel
from datetime import date, timedelta
import math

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
            date=m.date.date() if hasattr(m.date, 'date') else m.date,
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


class ScoreBreakdown(BaseModel):
    calmar: float = 0
    positive_days: float = 0
    net_pnl: float = 0
    volatility: float = 0
    tail_risk: float = 0


class LeaderboardEntry(BaseModel):
    address: str
    is_backfilled: bool
    score: float
    score_breakdown: ScoreBreakdown
    
    # PnL
    realized_pnl: float
    unrealized_pnl: float
    total_pnl: float
    
    # ROI
    roi_raw: float
    roi_adjusted: float
    
    # Risk
    max_drawdown_pct: Optional[float] = None
    positive_days_pct: Optional[float] = None
    
    # Activity
    trade_count: Optional[int] = None
    trades_per_day: Optional[float] = None
    active_days: Optional[int] = None
    
    # Costs
    fees_paid: Optional[float] = None
    funding_net: Optional[float] = None
    
    # Current state
    equity: Optional[float] = None
    
    # Flags
    flags: List[str] = []


def get_timeframe_days(timeframe: str) -> int:
    """Convert timeframe string to number of days."""
    mapping = {'7D': 7, '30D': 30, '90D': 90, 'ALL': 365 * 5}
    return mapping.get(timeframe, 7)


def calculate_score(
    roi: float,
    max_dd: float,
    positive_days_pct: float,
    total_pnl: float,
    daily_pnl_std: float,
    liquidations: int,
    worst_day_pct: float
) -> tuple[float, ScoreBreakdown]:
    """
    Calculate combined score with weighted components.
    Returns (total_score, breakdown)
    """
    breakdown = ScoreBreakdown()
    
    # 1. Calmar proxy (35%) - ROI / MaxDD
    if max_dd > 0.1:
        calmar = min(100, (roi / max_dd) * 10)  # Scale to 0-100
    else:
        calmar = min(100, roi) if roi > 0 else 0
    breakdown.calmar = max(0, calmar)
    
    # 2. Positive days % (25%)
    breakdown.positive_days = min(100, positive_days_pct)
    
    # 3. Net PnL score (20%) - log scale for large values
    if total_pnl > 0:
        pnl_score = min(100, math.log10(total_pnl + 1) * 20)
    else:
        pnl_score = max(0, 50 + total_pnl / 1000)  # Penalty for losses
    breakdown.net_pnl = max(0, pnl_score)
    
    # 4. Volatility penalty (10%) - lower std is better
    if daily_pnl_std > 0:
        vol_score = max(0, 100 - daily_pnl_std * 5)
    else:
        vol_score = 100
    breakdown.volatility = max(0, min(100, vol_score))
    
    # 5. Tail risk penalty (10%) - liquidations + worst day
    tail_penalty = liquidations * 10 + abs(worst_day_pct)
    breakdown.tail_risk = max(0, 100 - tail_penalty)
    
    # Weighted sum
    total = (
        breakdown.calmar * 0.35 +
        breakdown.positive_days * 0.25 +
        breakdown.net_pnl * 0.20 +
        breakdown.volatility * 0.10 +
        breakdown.tail_risk * 0.10
    )
    
    return total, breakdown


def get_risk_flags(
    max_dd: float,
    roi: float,
    trades_per_day: float,
    equity: float,
    liquidations: int
) -> List[str]:
    """Generate risk warning flags."""
    flags = []
    
    if max_dd > 30:
        flags.append("HIGH_DRAWDOWN")
    if roi > 500:
        flags.append("EXTREME_RETURNS")
    if trades_per_day > 100:
        flags.append("HIGH_FREQUENCY")
    if equity < 5000:
        flags.append("LOW_EQUITY")
    if liquidations > 0:
        flags.append("HAS_LIQUIDATIONS")
    
    return flags


from app.models import DerivedDayMetric, TrackedWallet, CandidateWallet

# ... (ScoreBreakdown and LeaderboardEntry classes are assumed to be above this, I will invoke replacement carefully)

@router.get("/leaderboard", response_model=List[LeaderboardEntry])
def get_leaderboard(
    timeframe: str = Query('7D', regex='^(7D|30D|90D|ALL)$'),
    mode: str = Query('tracked', regex='^(tracked|discovery|public)$'),
    min_equity: float = Query(1000, ge=0),
    max_equity: float = Query(10000000, ge=0),
    min_trades: int = Query(10, ge=0),
    min_active_days: int = Query(3, ge=0),
    max_drawdown: float = Query(50, ge=0, le=100),
    min_positive_days: float = Query(40, ge=0, le=100),
    exclude_hft: bool = Query(True),
    max_trades_per_day: int = Query(600, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get leaderboard with filtering and scoring.
    Returns top traders sorted by combined score.
    Mode: 'tracked' (default), 'discovery' (candidates), or 'public' (raw api data).
    """
    
    if mode == 'public':
        # Public Leaderboard Mode: Fetch from LeaderboardEntry table
        # This is the raw data from Hyperliquid public API
        entries = db.query(DbLeaderboardEntry).filter(
            DbLeaderboardEntry.window == timeframe
        ).order_by(DbLeaderboardEntry.metric_value.desc()).limit(100).all()
        
        # Fetch active tracked wallets for cross-referencing
        tracked_addresses = set(
            row[0] for row in db.query(TrackedWallet.address).filter(TrackedWallet.status == 'active').all()
        )
        
        results = []
        for e in entries:
            # Map DB entry to response model
            # We explicitly fill missing fields with 0/defaults
            
            # Determine flags
            current_flags = ["PUBLIC"]
            if e.address in tracked_addresses:
                current_flags.append("TRACKED")
            
            # Estimate score from PnL (metric_value)
            # This is a very rough proxy just for sorting/display compatibility
            score = min(100, math.log10(max(1, e.metric_value)) * 20) if e.metric_value > 0 else 0
            
            breakdown = ScoreBreakdown(
                calmar=0, positive_days=0, net_pnl=score, volatility=0, tail_risk=0
            )

            results.append(LeaderboardEntry(
                address=e.address,
                is_backfilled=False,
                score=score,
                score_breakdown=breakdown,
                realized_pnl=e.metric_value, # Using metric_value as PnL proxy
                unrealized_pnl=0,
                total_pnl=e.metric_value,
                roi_raw=e.roi or 0, 
                roi_adjusted=e.roi or 0,
                max_drawdown_pct=None,
                positive_days_pct=None,
                trade_count=None,
                trades_per_day=None,
                active_days=None,
                fees_paid=None,
                funding_net=None,
                equity=None,
                flags=current_flags
            ))
        return results
    
    if mode == 'discovery':
        # Discovery Mode: Fetch from candidate_wallets
        # Note: Candidates might not have full metrics derived yet.
        # We rely on cached metrics where available or return approximations.
        candidates = db.query(CandidateWallet).filter(
            CandidateWallet.status == 'candidate'
        ).all()
        
        results = []
        for c in candidates:
            # Basic filtering on cached metrics if available
            equity = c.cached_equity or 0
            trades = c.cached_trade_count or 0
            
            if equity < min_equity or equity > max_equity:
                continue
            # For discovery, we might relax trade count requirements if data is sparse
            if trades < min_trades and trades > 0: 
                # Keep it if it has SOME trades, to show potential
                pass
            elif trades == 0 and min_trades > 0:
                continue

            # Approximated Score for Discovery
            # We prize 'equity' and 'trade_count' as proxies for importance/activity
            # normalized roughly to 0-100 scale
            score_activity = min(100, trades / 10)
            score_equity = min(100, equity / 1000)
            score = (score_activity * 0.7) + (score_equity * 0.3)
            
            # Breakdown
            breakdown = ScoreBreakdown(
                calmar=0,
                positive_days=0,
                net_pnl=score_equity, # Proxy
                volatility=100, # Assume good
                tail_risk=100
            )

            results.append(LeaderboardEntry(
                address=c.address,
                is_backfilled=False, # Candidates are not backfilled
                score=score,
                score_breakdown=breakdown,
                realized_pnl=c.cached_pnl_7d or 0,
                unrealized_pnl=0,
                total_pnl=c.cached_pnl_7d or 0,
                roi_raw=c.cached_roi_7d or 0,
                roi_adjusted=c.cached_roi_7d or 0,
                max_drawdown_pct=0,
                positive_days_pct=0,
                trade_count=trades,
                trades_per_day=trades/7 if trades else 0,
                active_days=0, # Unknown
                fees_paid=0,
                funding_net=0,
                equity=equity,
                flags=["CANDIDATE"]
            ))
        
        # Sort by score desc
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:50] # Limit discovery results

    # 1. Get all active, backfilled wallets
    wallets = db.query(TrackedWallet).filter(
        TrackedWallet.status == 'active',
        TrackedWallet.is_backfilled == True
    ).all()
    
    results = []
    days = get_timeframe_days(timeframe)
    
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    
    for w in wallets:
        # Fetch metrics within range
        metrics = db.query(DerivedDayMetric).filter(
            DerivedDayMetric.address == w.address,
            DerivedDayMetric.date >= start_date,
            DerivedDayMetric.date <= end_date
        ).order_by(DerivedDayMetric.date.asc()).all()
        
        if not metrics:
            continue
        
        # Compute aggregates
        active_days = len(metrics)
        
        equity_start = metrics[0].equity_start or 0
        equity_end = metrics[-1].equity_end or 0
        
        realized_pnl = sum(m.realized_pnl or 0 for m in metrics)
        unrealized_pnl = metrics[-1].unrealized_pnl or 0
        fees_paid = sum(m.fees or 0 for m in metrics)
        funding_net = sum(m.funding or 0 for m in metrics)
        trade_count = sum(m.trade_count or 0 for m in metrics)
        
        deposits = sum(m.deposits or 0 for m in metrics)
        withdrawals = sum(m.withdrawals or 0 for m in metrics)
        net_flow = deposits - withdrawals
        
        # PnL calculation
        total_pnl = equity_end - equity_start - net_flow
        
        # ROI calculations
        denominator = equity_start + deposits
        roi_raw = 0.0
        roi_adjusted = 0.0
        if denominator > 0.1:
            roi_adjusted = (total_pnl / denominator) * 100.0
        if equity_start > 0.1:
            roi_raw = (total_pnl / equity_start) * 100.0
        
        # Risk metrics
        daily_pnls = [(m.realized_pnl or 0) + (m.funding or 0) - (m.fees or 0) for m in metrics]
        positive_days = sum(1 for p in daily_pnls if p > 0)
        positive_days_pct = (positive_days / active_days * 100) if active_days > 0 else 0
        
        # Max drawdown from daily metrics
        max_dd_values = [m.max_drawdown_pct or 0 for m in metrics if m.max_drawdown_pct]
        max_drawdown_pct = max(max_dd_values) if max_dd_values else 0
        
        # Volatility
        if len(daily_pnls) > 1:
            mean_pnl = sum(daily_pnls) / len(daily_pnls)
            variance = sum((p - mean_pnl) ** 2 for p in daily_pnls) / len(daily_pnls)
            daily_pnl_std = math.sqrt(variance)
        else:
            daily_pnl_std = 0
        
        # Worst day
        worst_day_pnl = min(daily_pnls) if daily_pnls else 0
        worst_day_pct = (worst_day_pnl / equity_start * 100) if equity_start > 0.1 else 0
        
        # Trades per day
        trades_per_day = trade_count / active_days if active_days > 0 else 0
        
        # Apply filters
        if equity_end < min_equity or equity_end > max_equity:
            continue
        if trade_count < min_trades:
            continue
        if active_days < min_active_days:
            continue
        if max_drawdown_pct > max_drawdown:
            continue
        if positive_days_pct < min_positive_days:
            continue
        if exclude_hft and trades_per_day > max_trades_per_day:
            continue
        
        # Calculate score
        score, breakdown = calculate_score(
            roi=roi_adjusted,
            max_dd=max_drawdown_pct,
            positive_days_pct=positive_days_pct,
            total_pnl=total_pnl,
            daily_pnl_std=daily_pnl_std,
            liquidations=0,  # TODO: track liquidations
            worst_day_pct=abs(worst_day_pct)
        )
        
        # Get risk flags
        flags = get_risk_flags(
            max_dd=max_drawdown_pct,
            roi=roi_adjusted,
            trades_per_day=trades_per_day,
            equity=equity_end,
            liquidations=0
        )
        
        results.append(LeaderboardEntry(
            address=w.address,
            is_backfilled=True,
            score=score,
            score_breakdown=breakdown,
            realized_pnl=realized_pnl,
            unrealized_pnl=unrealized_pnl,
            total_pnl=total_pnl,
            roi_raw=roi_raw,
            roi_adjusted=roi_adjusted,
            max_drawdown_pct=max_drawdown_pct,
            positive_days_pct=positive_days_pct,
            trade_count=trade_count,
            trades_per_day=round(trades_per_day, 1),
            active_days=active_days,
            fees_paid=fees_paid,
            funding_net=funding_net,
            equity=equity_end,
            flags=flags
        ))
    
    # Sort by score descending
    results.sort(key=lambda x: x.score, reverse=True)
    
    # Return top 10
    return results[:10]

