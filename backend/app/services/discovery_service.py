"""
Discovery Service for Hyperliquid Wallet Discovery.

Fetches data from public leaderboard endpoint (stats-data.hyperliquid.xyz).
Filters for consistency across timeframes.
Stores raw rankings in LeaderboardEntry.
Enqueues filtered wallets into CandidateWallet.
"""
import logging
from datetime import datetime
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models import CandidateWallet, DiscoveryRun, TrackedWallet, LeaderboardEntry
from app.services.hyperliquid_client import HyperliquidClient

logger = logging.getLogger(__name__)

class DiscoveryService:
    def __init__(self, db: Session):
        self.db = db
        self.client = HyperliquidClient()
        
    async def refresh_leaderboard(self) -> dict:
        """
        Main discovery task:
        1. Fetch public leaderboard
        2. Process rows & Timeframes
        3. Upsert LeaderboardEntry
        4. consistency check -> CandidateWallet
        """
        logger.info("Fetching public leaderboard...")
        data = await self.client.get_leaderboard()
        rows = data.get('leaderboardRows', [])
        logger.info(f"Got {len(rows)} rows. Processing...")
        
        # We need to map windows to our expected keys
        # API: [ ["day", {...}], ["week", {...}], ["month", {...}], ["allTime", {...}] ]
        # DB: '7D', '30D', '90D', 'ALL'
        window_map = {
            "day": "24H", # Not used directly in main tabs usually
            "week": "7D",
            "month": "30D",
            "allTime": "ALL"
            # What about 90D? Endpoint doesn't seem to have it implicitly?
            # We will just map available ones.
        }
        
        # Stats tracking
        processed_count = 0
        new_candidates = 0
        updated_candidates = 0
        
        # Clear old LeaderboardEntries? Or keep history?
        # User requested "store fetched_at". 
        # If we keep all, table grows fast (28k * 4 rows per fetch).
        # We should probably wipe old entries for the "Current Leaderboard" API view 
        # OR just filter by latest fetched_at in the query.
        # Efficient approach: Delete all rows? Or use a run_id?
        # Let's Delete All for MVP simplicity to ensure /leaderboard is fast and current.
        self.db.query(LeaderboardEntry).delete()
        self.db.commit()
        
        candidates_map = {} # address -> {windows_profitable: set(), avg_roi: float}
        
        current_time = datetime.now()
        
        for row in rows:
            address = row.get('ethAddress')
            if not address:
                continue
                
            address = address.lower()
            
            # Extract performances
            perfs = row.get('windowPerformances', [])
            # It's a list of [window_name, metrics_dict]
            
            # Track consistency for this wallet
            profitable_windows = set()
            
            for p in perfs:
                w_name = p[0]
                metrics = p[1] # {pnl, roi, vlm}
                
                db_window = window_map.get(w_name)
                if not db_window:
                    continue
                
                try:
                    pnl = float(metrics.get('pnl', 0))
                    roi = float(metrics.get('roi', 0))
                    vlm = float(metrics.get('vlm', 0))
                    
                    # Store Entry
                    entry = LeaderboardEntry(
                        address=address,
                        window=db_window,
                        rank=0, 
                        metric_value=pnl,
                        roi=roi,
                        fetched_at=current_time
                    )
                    self.db.add(entry)
                    
                    # Consistency Logic
                    if pnl > 0 and roi > 0:
                        profitable_windows.add(db_window)
                        
                except Exception:
                    pass
            
            # Check consistency
            # Criteria: Positive in at least 2 major windows (7D and 30D/ALL)?
            # Or just Profitable in "ALL" + "30D"?
            is_consistent = False
            if 'ALL' in profitable_windows:
                # If profitable all time, and at least one other short term window
                if '30D' in profitable_windows or '7D' in profitable_windows:
                    is_consistent = True
            
            if is_consistent:
                # Queue for candidate
                if address not in candidates_map:
                    candidates_map[address] = True

            processed_count += 1
            if processed_count % 1000 == 0:
                self.db.commit() # batch upsert
        
        self.db.commit()
        
        # Process Candidates
        for addr in candidates_map.keys():
            # Check if tracked
            tracked = self.db.query(TrackedWallet).filter(TrackedWallet.address == addr).first()
            if tracked:
                continue
                
            # Upsert Candidate
            cand = self.db.query(CandidateWallet).filter(CandidateWallet.address == addr).first()
            if not cand:
                cand = CandidateWallet(
                    address=addr,
                    source='leaderboard_consistency',
                    status='candidate',
                    notes='Discovered via multi-window profitability'
                )
                self.db.add(cand)
                new_candidates += 1
            else:
                cand.last_seen = current_time
                updated_candidates += 1
        
        self.db.commit()
        
        # Log Run
        run = DiscoveryRun(
            count_added=new_candidates,
            count_updated=updated_candidates,
            data_source="public_api",
            notes=f"Processed {processed_count} rows"
        )
        self.db.add(run)
        self.db.commit()
        
        return {
            "processed": processed_count,
            "new_candidates": new_candidates,
            "updated": updated_candidates
        }

    def get_discovery_stats(self) -> dict:
        """Get discovery statistics."""
        total = self.db.query(func.count(CandidateWallet.address)).scalar() or 0
        tracked = self.db.query(func.count(CandidateWallet.address)).filter(
            CandidateWallet.status == "tracked"
        ).scalar() or 0
        candidates = self.db.query(func.count(CandidateWallet.address)).filter(
            CandidateWallet.status == "candidate"
        ).scalar() or 0
        
        last_run = self.db.query(DiscoveryRun).order_by(
            DiscoveryRun.run_ts.desc()
        ).first()
        
        return {
            "total_discovered": total,
            "candidates": candidates,
            "tracked": tracked,
            "last_run": last_run.run_ts.isoformat() if last_run else None,
            "last_run_source": last_run.data_source if last_run else None
        }

def get_discovery_service(db: Session) -> DiscoveryService:
    """Factory function for dependency injection."""
    return DiscoveryService(db)

