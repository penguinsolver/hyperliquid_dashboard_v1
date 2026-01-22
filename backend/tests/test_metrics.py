from datetime import datetime, timezone
import pytest
from app.models import TrackedWallet, RawFill, DerivedDayMetric, SnapshotPosition
from app.services.metrics_service import calculate_daily_metrics

def test_metrics_empty_wallet(db_session):
    # Setup
    addr = "0xempty"
    db_session.add(TrackedWallet(address=addr))
    db_session.commit()
    
    # Run
    today = datetime.now(timezone.utc).date()
    metric = calculate_daily_metrics(db_session, addr, today)
    
    # Assert
    assert metric.realized_pnl == 0.0
    assert metric.trade_count == 0
    assert metric.fees == 0.0
    assert metric.unrealized_pnl == 0.0

def test_metrics_active_wallet(db_session):
    # Setup
    addr = "0xactive"
    db_session.add(TrackedWallet(address=addr))
    
    # Start of today (UTC) for timestamp gen
    today = datetime.now(timezone.utc).date()
    start_of_day = datetime(today.year, today.month, today.day, tzinfo=timezone.utc)
    ts_now = int(start_of_day.timestamp() * 1000) + 1000
    
    # Add Fill
    db_session.add(RawFill(
        fill_hash="hash1",
        address=addr,
        coin="ETH",
        side="B",
        px=2000.0,
        sz=1.0,
        time=ts_now,
        fee=1.0,
        closed_pnl=50.0 # Profit!
    ))
    
    # Add Snapshot (Unrealized)
    db_session.add(SnapshotPosition(
        address=addr,
        coin="ETH",
        snapshot_time=start_of_day, # Technically this timestamp needs to be < tomorrow
        unrealized_pnl=100.0,
        entry_px=2000.0,
        szi=1.0
    ))
    db_session.commit()
    
    # Run
    metric = calculate_daily_metrics(db_session, addr, today)
    
    # Assert
    assert metric.realized_pnl == 50.0
    assert metric.fees == 1.0
    assert metric.trade_count == 1
    assert metric.unrealized_pnl == 100.0
    assert metric.date.date() == today
