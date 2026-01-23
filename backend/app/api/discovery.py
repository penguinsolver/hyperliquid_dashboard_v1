"""
Discovery API Endpoints.

Provides endpoints for wallet discovery:
- List candidate wallets
- Track a candidate
- Get discovery statistics
- Initialize seed wallets
"""
from fastapi import APIRouter, Depends, Query, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db
from app.models import CandidateWallet, TrackedWallet
from app.services.discovery_service import DiscoveryService

router = APIRouter()


class CandidateWalletResponse(BaseModel):
    address: str
    first_seen: Optional[datetime]
    last_seen: Optional[datetime]
    source: Optional[str]
    status: Optional[str]
    notes: Optional[str]
    cached_equity: Optional[float]
    cached_pnl_7d: Optional[float]
    cached_roi_7d: Optional[float]
    cached_trade_count: Optional[int]
    metrics_updated_at: Optional[datetime]


class DiscoveryStatsResponse(BaseModel):
    total_discovered: int
    candidates: int
    tracked: int
    last_run: Optional[str]
    last_run_source: Optional[str]


class TrackWalletRequest(BaseModel):
    address: str


class AddCandidateRequest(BaseModel):
    address: str
    notes: Optional[str] = ""


@router.get("/candidates", response_model=List[CandidateWalletResponse])
def get_candidates(
    status: Optional[str] = Query(None, description="Filter by status: candidate, tracked, rejected"),
    source: Optional[str] = Query(None, description="Filter by source: seed, manual, community"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """
    Get list of discovered candidate wallets.
    These are wallets discovered from external sources that can be promoted to full tracking.
    """
    service = DiscoveryService(db)
    candidates = service.get_candidates(status=status, source=source, limit=limit)
    
    return [
        CandidateWalletResponse(
            address=c.address,
            first_seen=c.first_seen,
            last_seen=c.last_seen,
            source=c.source,
            status=c.status,
            notes=c.notes,
            cached_equity=c.cached_equity,
            cached_pnl_7d=c.cached_pnl_7d,
            cached_roi_7d=c.cached_roi_7d,
            cached_trade_count=c.cached_trade_count,
            metrics_updated_at=c.metrics_updated_at
        )
        for c in candidates
    ]


@router.get("/stats", response_model=DiscoveryStatsResponse)
def get_discovery_stats(db: Session = Depends(get_db)):
    """
    Get discovery statistics including total discovered, tracked, and last run info.
    """
    service = DiscoveryService(db)
    stats = service.get_discovery_stats()
    return DiscoveryStatsResponse(**stats)


@router.post("/track")
def track_candidate(request: TrackWalletRequest, db: Session = Depends(get_db)):
    """
    Promote a candidate wallet to fully tracked status.
    This will initiate data ingestion for the wallet.
    """
    service = DiscoveryService(db)
    tracked = service.track_candidate(request.address)
    
    if tracked:
        return {
            "status": "success",
            "message": f"Wallet {request.address} is now being tracked",
            "address": tracked.address
        }
    else:
        raise HTTPException(status_code=400, detail="Failed to track wallet")


@router.post("/add")
def add_candidate(request: AddCandidateRequest, db: Session = Depends(get_db)):
    """
    Add a new candidate wallet manually.
    """
    service = DiscoveryService(db)
    candidate = service.add_candidate(
        address=request.address,
        source="manual",
        notes=request.notes or ""
    )
    
    return {
        "status": "success",
        "message": f"Added candidate {request.address}",
        "address": candidate.address
    }


@router.post("/initialize-seeds")
def initialize_seeds(db: Session = Depends(get_db)):
    """
    Initialize the candidate wallets table with seed wallets.
    Safe to call multiple times - existing wallets will just be updated.
    """
    service = DiscoveryService(db)
    count = service.initialize_seed_wallets()
    
    stats = service.get_discovery_stats()
    
    return {
        "status": "success",
        "new_candidates_added": count,
        "total_candidates": stats["total_discovered"]
    }


@router.post("/refresh")
async def refresh_discovery(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Trigger a background refresh of the public leaderboard discovery.
    """
    service = DiscoveryService(db)
    
    # We run this in background because it fetches large data
    background_tasks.add_task(run_discovery_refresh, service)
    
    return {"status": "started", "message": "Discovery refresh started in background"}

async def run_discovery_refresh(service: DiscoveryService):
    """Helper to run async method from sync background task wrapper if needed."""
    try:
        await service.refresh_leaderboard()
    except Exception as e:
        print(f"Error in discovery refresh: {e}")
