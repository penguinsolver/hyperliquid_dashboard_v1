
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, BigInteger, JSON, Index, UniqueConstraint
from sqlalchemy.sql import func
from .database import Base

class TrackedWallet(Base):
    __tablename__ = "tracked_wallets"

    address = Column(String, primary_key=True, index=True)
    is_pinned = Column(Boolean, default=False)
    status = Column(String, default="active") # active, inactive, error, skipped
    skip_reason = Column(String, nullable=True) # New field
    
    is_backfilled = Column(Boolean, default=False)
    
    first_seen_time = Column(DateTime(timezone=True), server_default=func.now())
    last_seen_time = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Ingestion Cursors
    last_fills_ts = Column(BigInteger, default=0) # milliseconds
    last_funding_ts = Column(BigInteger, default=0)
    last_ledger_ts = Column(BigInteger, default=0)
    last_state_ts = Column(BigInteger, default=0)

class LeaderboardEntry(Base):
    __tablename__ = "leaderboard_entries"
    
    # Composite PK: Address + Window (+ Rank? No, Rank changes, Address+Window unique per snapshot?)
    # User said: "address, window, rank, metric_value, fetched_at"
    # We might want to clear this table on every fetch or store history.
    # Storing history is safer? But might grow large.
    # Let's add an ID for safety and composite Index.
    
    id = Column(Integer, primary_key=True, index=True)
    address = Column(String, index=True)
    window = Column(String, index=True) # '7d', '30d'
    rank = Column(Integer)
    metric_value = Column(Float) # PnL or ROI value
    roi = Column(Float) # Explicit ROI
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index('idx_leaderboard_window_rank', 'window', 'rank'),
    )

class RawFill(Base):
    __tablename__ = "raw_fills"

    # Composite primary key or unique constraint hash
    # User requested: hash(address + coin + side + px + sz + time + oid)
    # We will store the hash as the ID
    fill_hash = Column(String, primary_key=True)
    
    address = Column(String, index=True)
    coin = Column(String, index=True)
    side = Column(String) # 'B' or 'A' (Bid/Ask) or 'Long/Short'? HL uses 'B'/'A' usually or 'buy'/'sell' in API
    px = Column(Float)
    sz = Column(Float)
    time = Column(BigInteger, index=True) # milliseconds
    oid = Column(BigInteger) # order id, might not be unique across all time/markets?
    tid = Column(BigInteger) # trade id from HL
    
    fee = Column(Float)
    fee_token = Column(String)
    
    closed_pnl = Column(Float, nullable=True)
    dir = Column(String) # 'Open Long', 'Close Short', etc.
    
    # Store full raw JSON just in case
    raw_json = Column(JSON)

    __table_args__ = (
        Index('idx_fills_addr_time', 'address', 'time'),
    )

class RawFunding(Base):
    __tablename__ = "raw_funding"
    
    id = Column(Integer, primary_key=True, index=True)
    address = Column(String, index=True)
    coin = Column(String)
    time = Column(BigInteger, index=True)
    usdc = Column(Float)
    szi = Column(Float)
    funding_rate = Column(Float)

    # Unique constraint to avoid dupes? 
    # Usually address + coin + time is unique enough for funding?
    __table_args__ = (
        UniqueConstraint('address', 'coin', 'time', name='uix_funding_addr_coin_time'),
    )

class RawLedger(Base):
    __tablename__ = "raw_ledger"
    
    # Non-funding ledger updates (deposits, withdrawals, transfers)
    id = Column(Integer, primary_key=True, index=True)
    address = Column(String, index=True)
    time = Column(BigInteger, index=True)
    coin = Column(String)
    type = Column(String) # 'deposit', 'withdraw', 'transfer', 'liquidation'
    amount = Column(Float)
    hash = Column(String) # tx hash if available OR computed hash for idempotency
    
    raw_json = Column(JSON)

    __table_args__ = (
         UniqueConstraint('address', 'time', 'type', 'amount', name='uix_ledger_dedup'),
    )

class SnapshotPosition(Base):
    __tablename__ = "snapshot_positions"
    
    id = Column(Integer, primary_key=True, index=True)
    address = Column(String, index=True)
    snapshot_time = Column(DateTime(timezone=True), server_default=func.now())
    
    coin = Column(String)
    entry_px = Column(Float)
    szi = Column(Float)
    unrealized_pnl = Column(Float)
    leverage = Column(JSON) # logic might vary
    
    # Store account-level equity here (duplicated per position for now, or just on 1st position)
    account_value = Column(Float, nullable=True)
    
    position_json = Column(JSON) # full position state object

class DerivedDayMetric(Base):
    __tablename__ = "derived_day_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    address = Column(String, index=True)
    date = Column(DateTime) # Truncated to day
    
    # Performance
    realized_pnl = Column(Float, default=0)
    unrealized_pnl = Column(Float, default=0) # EOD snapshot
    fees = Column(Float, default=0)
    funding = Column(Float, default=0)
    
    # Activity
    trade_count = Column(Integer, default=0)
    volume = Column(Float, default=0)
    
    # Cashflow
    deposits = Column(Float, default=0)
    withdrawals = Column(Float, default=0)
    
    # Snapshot / Computed
    equity_start = Column(Float, default=0)
    equity_end = Column(Float, default=0)
    roi_percentage = Column(Float, default=0) # Simple daily ROI
    
    # Risk
    max_drawdown_pct = Column(Float)
    max_drawdown_abs = Column(Float)
    
    __table_args__ = (
        UniqueConstraint('address', 'date', name='uix_day_metric'),
        Index('idx_day_metrics_addr_date', 'address', 'date'),
    )

class LeaderboardSnapshot(Base):
    __tablename__ = "leaderboard_snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    timeframe = Column(String) # '7D', '30D', '90D', 'ALL'
    
    # The actual ranked list
    rankings = Column(JSON) # List of {rank, address, score, relevant_metrics...}
    
    # Audit trail
    filter_config = Column(JSON) # Weights, thresholds used


class CandidateWallet(Base):
    """
    Discovered wallet candidates for the discovery leaderboard.
    These are wallets found from external sources (seed lists, community submissions)
    that can be promoted to TrackedWallet for full data ingestion.
    """
    __tablename__ = "candidate_wallets"
    
    address = Column(String, primary_key=True, index=True)
    first_seen = Column(DateTime(timezone=True), server_default=func.now())
    last_seen = Column(DateTime(timezone=True), onupdate=func.now())
    source = Column(String, default='seed')  # 'seed', 'manual', 'community', 'vault'
    status = Column(String, default='candidate')  # 'candidate', 'tracked', 'rejected'
    notes = Column(String, nullable=True)
    
    # Cached metrics for quick leaderboard display (updated periodically)
    cached_equity = Column(Float, nullable=True)
    cached_pnl_7d = Column(Float, nullable=True)
    cached_roi_7d = Column(Float, nullable=True)
    cached_trade_count = Column(Integer, nullable=True)
    metrics_updated_at = Column(DateTime(timezone=True), nullable=True)


class DiscoveryRun(Base):
    """
    Audit log for discovery operations (seeding, community imports, etc.)
    """
    __tablename__ = "discovery_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    run_ts = Column(DateTime(timezone=True), server_default=func.now())
    count_added = Column(Integer, default=0)
    count_updated = Column(Integer, default=0)
    data_source = Column(String)  # 'seed_init', 'manual_add', 'community_import'
    notes = Column(String, nullable=True)
    error = Column(String, nullable=True)
