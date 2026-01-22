from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from app.models import TrackedWallet, RawFill, RawFunding, RawLedger, DerivedDayMetric, SnapshotPosition
from datetime import datetime, timedelta, timezone

def calculate_daily_metrics(db: Session, address: str, target_date: datetime.date = None):
    """
    Calculate metrics for a specific day.
    If target_date is None, calculate for ALL days since first seen? 
    Or mostly just 'yesterday' and 'today'.
    For MVP, let's calculate 'today' (live) and 'yesterday' (final).
    """
    if not target_date:
        # Use UTC date
        target_date = datetime.now(timezone.utc).date()
        
    start_of_day = datetime(target_date.year, target_date.month, target_date.day, tzinfo=timezone.utc)
    end_of_day = start_of_day + timedelta(days=1)
    
    start_ts = int(start_of_day.timestamp() * 1000)
    end_ts = int(end_of_day.timestamp() * 1000)
    
    # 1. Aggregates from Fills
    fill_stats = db.query(
        func.count(RawFill.fill_hash),
        func.sum(RawFill.closed_pnl),
        func.sum(RawFill.fee),
        func.sum(RawFill.sz * RawFill.px) # Volume approx
    ).filter(
        RawFill.address == address,
        RawFill.time >= start_ts,
        RawFill.time < end_ts
    ).first()
    
    trade_count = fill_stats[0] or 0
    realized_pnl = fill_stats[1] or 0.0
    fees = fill_stats[2] or 0.0
    volume = fill_stats[3] or 0.0
    
    # 2. Aggregates from Funding
    funding_total = db.query(func.sum(RawFunding.usdc)).filter(
        RawFunding.address == address,
        RawFunding.time >= start_ts,
        RawFunding.time < end_ts
    ).scalar() or 0.0
    
    # 3. Aggregates from Ledger (Cashflow)
    ledger_items = db.query(RawLedger).filter(
        RawLedger.address == address,
        RawLedger.time >= start_ts,
        RawLedger.time < end_ts
    ).all()
    
    deposits = sum(i.amount for i in ledger_items if i.type == 'deposit')
    withdrawals = sum(abs(i.amount) for i in ledger_items if i.type == 'withdraw')
    
    # 4. Snapshot Logic for Equity EOD
    # Find the snapshot closest to EOD (but before EOD)
    eod_snapshot = db.query(SnapshotPosition).filter(
        SnapshotPosition.address == address,
        SnapshotPosition.snapshot_time < end_of_day
    ).order_by(SnapshotPosition.snapshot_time.desc()).first()
    
    equity_end = 0.0
    unrealized_pnl_eod = 0.0
    if eod_snapshot:
         equity_end = eod_snapshot.account_value or 0.0
         unrealized_pnl_eod = db.query(func.sum(SnapshotPosition.unrealized_pnl)).filter(
            SnapshotPosition.address == address,
            SnapshotPosition.snapshot_time == eod_snapshot.snapshot_time
         ).scalar() or 0.0
    
    # 5. Equity Start
    # Try to find previous day metric
    prev_metric = db.query(DerivedDayMetric).filter(
        DerivedDayMetric.address == address,
        DerivedDayMetric.date == (start_of_day - timedelta(days=1))
    ).first()
    
    equity_start = prev_metric.equity_end if prev_metric else 0.0
    
    # 6. ROI Calculation (Simple Cashflow-Adjusted)
    # PnL = EquityEnd - EquityStart - NetCashflow
    # NetCashflow = Deposits - Withdrawals
    net_cashflow = deposits - withdrawals
    
    pnl = 0.0
    roi = 0.0
    
    # If we have valid equity snapshots (preferred source of truth)
    if equity_end > 0 or equity_start > 0:
        pnl = equity_end - equity_start - net_cashflow
        
        # Denominator: Start Equity + Inflows (Deposits)
        # This mitigates the impact of withdrawals inflating ROI artificially
        denominator = equity_start + deposits
        
        if denominator > 0.1: # Avoid div by zero or tiny numbers
            roi = (pnl / denominator) * 100.0
        else:
             # If denominator is 0 (new account, no deposit?), and PnL exists?
             # Edge case. If PnL > 0 and denominator 0 -> Infinite return?
             # Cap or zero it.
             roi = 0.0
    else:
        # Fallback if snapshots missing: use Realized PnL approximation
        pnl = realized_pnl + funding_total - fees
        # Denominator? We don't have equity. Cannot compute meaningful ROI.
        roi = 0.0
    
    # 7. Result Object
    metric = db.query(DerivedDayMetric).filter(
        DerivedDayMetric.address == address,
        DerivedDayMetric.date == start_of_day
    ).first()
    
    if not metric:
        metric = DerivedDayMetric(address=address, date=start_of_day)
        
    metric.realized_pnl = realized_pnl
    metric.unrealized_pnl = unrealized_pnl_eod
    metric.fees = fees
    metric.funding = funding_total
    metric.trade_count = trade_count
    metric.volume = volume
    metric.deposits = deposits
    metric.withdrawals = withdrawals
    
    metric.equity_start = equity_start
    metric.equity_end = equity_end
    metric.roi_percentage = roi
    
    db.add(metric)
    db.commit()
    return metric

def update_all_metrics(db: Session, address: str):
    # Determine date range from first seen to now
    wallet = db.query(TrackedWallet).filter(TrackedWallet.address == address).first()
    if not wallet:
        return
        
    # Start form first trade or first seen
    # For simplicity, look at last 7 days + today
    today = datetime.now(timezone.utc).date()
    for i in range(7):
        d = today - timedelta(days=i)
        calculate_daily_metrics(db, address, d)
