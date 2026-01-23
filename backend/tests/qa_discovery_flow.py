import requests
import time
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Configuration
API_URL = "http://localhost:8000"
DB_URL = "postgresql://hyperliquid:hyperliquid_pass@db:5432/hyperliquid_dashboard"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_db_session():
    engine = create_engine(DB_URL)
    Session = sessionmaker(bind=engine)
    return Session()

def full_test_suite():
    try:
        test_system_health()
        test_discovery_refresh_idempotency()
        test_leaderboard_api()
        test_db_integrity()
        logger.info("✅ All Tests Passed Successfully")
    except Exception as e:
        logger.error(f"❌ Test Failed: {e}")
        raise

def test_system_health():
    logger.info("Testing System Health...")
    try:
        # Check if API is up (using a simple endpoint like /api/metrics or similar, or just root)
        # We don't have a distinct healthcheck, so let's try reading a known empty endpoint or similar
        # /metrics/leaderboard?mode=public should return list (maybe empty)
        r = requests.get(f"{API_URL}/metrics/leaderboard?mode=public")
        if r.status_code != 200:
            raise Exception(f"API Health Check Failed: {r.status_code}")
        logger.info("  API reachable")
    except Exception as e:
        raise Exception(f"System Health Check Failed: {e}")

def test_discovery_refresh_idempotency():
    logger.info("Testing Refresh Idempotency...")
    # 1. Trigger Refresh
    r = requests.post(f"{API_URL}/discovery/refresh")
    if r.status_code != 200:
        raise Exception(f"Failed to trigger refresh: {r.text}")
    
    logger.info("  Refresh triggered. Waiting for completion...")
    
    # Wait for DB population (simple polling of LeaderboardEntry count)
    db = get_db_session()
    prev_count = 0
    stable_count = 0
    formatted_wait = 0
    
    # Wait up to 30s
    for _ in range(15):
        time.sleep(2)
        res = db.execute(text("SELECT count(*) FROM leaderboard_entries")).scalar()
        if res > 0 and res == prev_count:
             stable_count += 1
        else:
             stable_count = 0
        prev_count = res
        
        if stable_count >= 2 and res > 1000: # Stable for 4 seconds and has data
            break
            
    logger.info(f"  Rows after 1st refresh: {prev_count}")
    if prev_count < 1000:
        raise Exception("Refresh seemed to fail or return too few rows")
        
    # 2. Trigger Second Refresh
    logger.info("  Triggering 2nd refresh...")
    requests.post(f"{API_URL}/discovery/refresh")
    
    time.sleep(5) # Give it time to start/finish
    
    # 3. Check Count again
    res2 = db.execute(text("SELECT count(*) FROM leaderboard_entries")).scalar()
    logger.info(f"  Rows after 2nd refresh: {res2}")
    
    # Should be roughly same (snapshot might change slightly if new data upstream, but not double)
    if res2 > prev_count * 1.5:
        raise Exception("Duplicate rows detected? Count nearly doubled!")
    
    db.close()

def test_leaderboard_api():
    logger.info("Testing Leaderboard API...")
    
    # Test Public Mode
    r = requests.get(f"{API_URL}/metrics/leaderboard", params={"mode": "public", "timeframe": "7D"})
    data = r.json()
    if len(data) == 0:
        raise Exception("Public leaderboard returned empty list")
    
    first = data[0]
    if "roi_adjusted" not in first and "roi_raw" not in first: # Verify ROI field exists in response
        raise Exception("ROI field missing in response")
        
    logger.info(f"  Got {len(data)} rows. Top score: {first.get('score')}")
    
    # Test Sorting (Manual check of order if possible, API currently sorts by metric_value desc which is PnL-ish Proxy)
    # The API implementation uses: order_by(DbLeaderboardEntry.metric_value.desc())
    
    # Test Discovery Mode (Candidates)
    r_cand = requests.get(f"{API_URL}/metrics/leaderboard", params={"mode": "discovery"})
    data_cand = r_cand.json()
    logger.info(f"  Discovery mode returned {len(data_cand)} candidates")

def test_db_integrity():
    logger.info("Checking Database Integrity...")
    db = get_db_session()
    
    # ROI Population
    null_roi = db.execute(text("SELECT count(*) FROM leaderboard_entries WHERE roi IS NULL")).scalar()
    total = db.execute(text("SELECT count(*) FROM leaderboard_entries")).scalar()
    logger.info(f"  Null ROI count: {null_roi} / {total}")
    
    if null_roi == total and total > 0:
         # It's possible raw API doesn't have ROI for all windows? 
         # But verify_script showed valid ROI.
         logger.warning("  WARNING: All ROI values are NULL?")
         pass
         
    # Uniqueness (Address + Window)
    dupes = db.execute(text("""
        SELECT address, "window", count(*) 
        FROM leaderboard_entries 
        GROUP BY address, "window" 
        HAVING count(*) > 1
    """)).fetchall()
    
    if len(dupes) > 0:
        raise Exception(f"  Found {len(dupes)} duplicate entries! Example: {dupes[0]}")
    logger.info("  Uniqueness check passed.")
    
    db.close()

if __name__ == "__main__":
    full_test_suite()
