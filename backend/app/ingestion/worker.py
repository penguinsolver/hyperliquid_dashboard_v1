
import asyncio
import logging
import hashlib
import json
from datetime import datetime
from sqlalchemy.orm import Session
from app.services.hyperliquid_client import HyperliquidClient
from app.models import TrackedWallet, RawFill, RawFunding, RawLedger, SnapshotPosition
from app.database import SessionLocal
from app.services.metrics_service import update_all_metrics

logger = logging.getLogger(__name__)

client = HyperliquidClient()

# Configuration for Guardrails
MIN_EQUITY = 1000.0     # $1000 min equity
MAX_EQUITY = 10_000_000.0
MIN_TRADES = 10
MAX_TRADES_PER_DAY = 600 # HFT filter

def generate_fill_hash(user_addr, fill):
    # Deterministic hash for fills to avoid duplicates
    raw_str = f"{user_addr}_{fill.get('coin')}_{fill.get('side')}_{fill.get('px')}_{fill.get('sz')}_{fill.get('time')}_{fill.get('oid')}"
    return hashlib.sha256(raw_str.encode()).hexdigest()

async def check_stage_a_guardrails(db: Session, wallet: TrackedWallet) -> bool:
    """
    Stage A: Quick check using clearinghouseState.
    Returns True if passed (or safe to proceed), False if skipped.
    """
    try:
        state = await client.get_clearinghouse_state(wallet.address)
        margin_summary = state.get('marginSummary', {})
        equity = float(margin_summary.get('accountValue', 0))
        
        # 1. Equity Check
        if equity < MIN_EQUITY:
            wallet.status = 'skipped'
            wallet.skip_reason = f"Low Equity: ${equity:.2f} < ${MIN_EQUITY}"
            db.commit()
            logger.info(f"Skipping {wallet.address}: {wallet.skip_reason}")
            return False
            
        if equity > MAX_EQUITY:
            # Maybe whale or exchange hot wallet?
            # We skip really huge ones to be safe, or flag them?
            wallet.status = 'skipped'
            wallet.skip_reason = f"High Equity (Whale/Exch): ${equity:.2f}"
            db.commit()
            logger.info(f"Skipping {wallet.address}: {wallet.skip_reason}")
            return False
            
        # 2. Activity Check (Lite)
        # We can't easily check 'trades per day' without fetching fills.
        # But we can check if they have ANY positions open?
        # Not a hard requirement. We proceed to Stage B.
        
        return True
        
    except Exception as e:
        logger.error(f"Stage A check failed for {wallet.address}: {e}")
        # If API fails, we don't skip, we just retry later?
        return True # Tentative pass to avoid getting stuck? Or False?
        # False is safer.
        return False

async def ingest_wallet_fills(db: Session, wallet: TrackedWallet):
    # Logic similar to before but with HFT guardrail during fetch?
    # Actually, we can check fill count after first page?
    
    logger.info(f"Ingesting fills for {wallet.address} from {wallet.last_fills_ts}")
    has_more = True
    start_time = int(wallet.last_fills_ts)
    total_new = 0
    
    while has_more:
        # Fetch batch
        fills = await client.get_user_fills_by_time(wallet.address, start_time)
        if not fills:
            break
            
        new_fills_count = 0
        max_ts = start_time
        processed_hashes = set()
        
        for f in fills:
            ts = f['time']
            if ts > max_ts:
                max_ts = ts
                
            f_hash = generate_fill_hash(wallet.address, f)
            if f_hash in processed_hashes:
                continue
            
            existing = db.query(RawFill).filter(RawFill.fill_hash == f_hash).first()
            if not existing:
                try:
                    db_fill = RawFill(
                        fill_hash=f_hash,
                        address=wallet.address,
                        coin=f.get('coin', 'UNKNOWN'),
                        side=f.get('side', ''),
                        px=float(f.get('px', 0)),
                        sz=float(f.get('sz', 0)),
                        time=ts,
                        oid=f.get('oid'),
                        tid=f.get('tid'),
                        fee=float(f.get('fee', 0)),
                        fee_token=f.get('feeToken', ''),
                        closed_pnl=float(f.get('closedPnl') or 0),
                        dir=f.get('dir', ''),
                        raw_json=f
                    )
                    db.add(db_fill)
                    processed_hashes.add(f_hash)
                    new_fills_count += 1
                except Exception as e:
                    logger.error(f"Error inserting fill {f_hash}: {e}")
        
        db.commit()
        total_new += new_fills_count
        
        if new_fills_count == 0:
            has_more = False
        else:
            start_time = max_ts
            wallet.last_fills_ts = max_ts
            db.commit()
            
            # Rate limit / Safety
            await asyncio.sleep(0.2)
            
            # HFT Guardrail Check (Approximate)
            # If we fetched > 2000 fills in one go, we might want to check the time range?
            # UserFillsByTime returns e.g. 1000 fills?
            # If 1000 fills happen in 1 minute, that's HFT.
            if total_new > 2000:
                # Basic check: are we stuck in the same day?
                # For now, just a hard cap on ingestion per run to avoid infinite loop
                logger.warning(f"Hit batch limit (2000 fills) for {wallet.address}, pausing ingestion for now.")
                has_more = False 

async def ingest_wallet_funding(db: Session, wallet: TrackedWallet):
    # Simplified version of previous logic
    logger.info(f"Ingesting funding for {wallet.address}")
    start_time = int(wallet.last_funding_ts)
    
    funding = await client.get_user_funding(wallet.address, start_time)
    if not funding:
        return

    max_ts = start_time
    for item in funding:
        ts = item['time']
        if ts > max_ts:
            max_ts = ts
            
        try:
            coin = item.get('coin')
            exists = db.query(RawFunding).filter(
                RawFunding.address == wallet.address, 
                RawFunding.coin == coin,
                RawFunding.time == ts
            ).first()
            
            if not exists:
                db_fund = RawFunding(
                    address=wallet.address,
                    coin=coin,
                    time=ts,
                    usdc=float(item.get('usdc', 0)),
                    szi=float(item.get('szi', 0)),
                    funding_rate=float(item.get('fundingRate', 0))
                )
                db.add(db_fund)
        except Exception as e:
            logger.error(f"Error funding: {e}")
            
    wallet.last_funding_ts = max_ts + 1
    db.commit()

async def ingest_wallet_ledger(db: Session, wallet: TrackedWallet):
    logger.info(f"Ingesting ledger for {wallet.address}")
    start_time = int(wallet.last_ledger_ts)
    
    updates = await client.get_user_non_funding_ledger_updates(wallet.address, start_time)
    if not updates:
        return
        
    max_ts = start_time
    for item in updates:
        ts = item['time']
        if ts > max_ts:
            max_ts = ts
        
        item_hash = item.get('hash')
        exists = db.query(RawLedger).filter(
            RawLedger.address == wallet.address,
            RawLedger.hash == item_hash
        ).first()
        
        if not exists:
            delta = item.get('delta', {})
            db_ledger = RawLedger(
                address=wallet.address,
                time=ts,
                coin='USDC',
                type=delta.get('type', 'unknown'),
                amount=float(delta.get('usdc', 0)),
                hash=item_hash,
                raw_json=item
            )
            db.add(db_ledger)
            
    wallet.last_ledger_ts = max_ts + 1
    db.commit()

async def ingest_wallet_snapshot(db: Session, wallet: TrackedWallet):
    # Throttle: 60s
    now_ms = int(datetime.now().timestamp() * 1000)
    if wallet.last_state_ts and (now_ms - wallet.last_state_ts < 60000):
        return

    state = await client.get_clearinghouse_state(wallet.address)
    margin = state.get('marginSummary', {})
    account_value = float(margin.get('accountValue', 0))
    
    # Insert positions
    positions = state.get('assetPositions', [])
    for p in positions:
        pos = p.get('position', {})
        szi = float(pos.get('szi', 0))
        if szi == 0: continue
        
        snap = SnapshotPosition(
            address=wallet.address,
            coin=pos.get('coin'),
            entry_px=float(pos.get('entryPx', 0)),
            szi=szi,
            unrealized_pnl=float(pos.get('unrealizedPnl', 0)),
            leverage=pos.get('leverage'),
            account_value=account_value,
            position_json=p
        )
        db.add(snap)
    
    wallet.last_state_ts = now_ms
    wallet.last_seen_time = datetime.now()
    db.commit()

async def process_wallet(address: str):
    db = SessionLocal()
    try:
        wallet = db.query(TrackedWallet).filter(TrackedWallet.address == address).first()
        if not wallet:
            return
            
        if wallet.status != 'active':
            # Skip non-active
            return
            
        # --- STAGE A: GUARDRAILS ---
        # Only run Stage A check periodically or on first run?
        # Let's run it if we haven't seen them in a while or if we want to re-validate?
        # For now, let's run it every time but lightweight.
        pass_stage_a = await check_stage_a_guardrails(db, wallet)
        if not pass_stage_a:
            return # Wallet status updated to skipped
            
        # --- STAGE B: INGESTION ---
        try:
            await ingest_wallet_fills(db, wallet)
            await ingest_wallet_funding(db, wallet)
            await ingest_wallet_ledger(db, wallet)
            await ingest_wallet_snapshot(db, wallet)
            
            # Metrics
            update_all_metrics(db, wallet.address)
            
            # Backfill check
            now_ms = int(datetime.now().timestamp() * 1000)
            if wallet.last_fills_ts > (now_ms - 7200000) and not wallet.is_backfilled:
                wallet.is_backfilled = True
                db.commit()
                
        except Exception as e:
            logger.error(f"Ingestion Error {address}: {e}")
            
    finally:
        db.close()

async def worker_loop():
    logger.info("Worker started")
    while True:
        try:
            db = SessionLocal()
            # prioritization: active wallets
            wallets = db.query(TrackedWallet).filter(TrackedWallet.status == 'active').all()
            db.close()
            
            if not wallets:
                await asyncio.sleep(5)
                continue
                
            for w in wallets:
                await process_wallet(w.address)
                await asyncio.sleep(1) # Pace between wallets
                
        except Exception as e:
            logger.error(f"Worker loop error: {e}")
            await asyncio.sleep(5)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    asyncio.run(worker_loop())
