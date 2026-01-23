import asyncio
import logging
from app.database import SessionLocal
from app.services.discovery_service import DiscoveryService
from app.models import LeaderboardEntry, CandidateWallet

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_refresh():
    db = SessionLocal()
    service = DiscoveryService(db)
    
    logger.info("Starting refresh_leaderboard...")
    stats = await service.refresh_leaderboard()
    logger.info(f"Refresh stats: {stats}")
    
    # Verify LeaderboardEntry
    count = db.query(LeaderboardEntry).count()
    logger.info(f"LeaderboardEntry count: {count}")
    
    if count > 0:
        sample = db.query(LeaderboardEntry).first()
        logger.info(f"Sample Entry: {sample.address} Window={sample.window} PnL={sample.metric_value} ROI={sample.roi}")
        
    # Verify Candidates
    cand_count = db.query(CandidateWallet).count()
    logger.info(f"CandidateWallet count: {cand_count}")
    
    db.close()

if __name__ == "__main__":
    asyncio.run(test_refresh())
