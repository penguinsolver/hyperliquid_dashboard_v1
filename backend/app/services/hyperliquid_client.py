import asyncio
import time
import httpx
import logging
from typing import Optional, Dict, List, Any

logger = logging.getLogger(__name__)

class RateLimiter:
    """
    Weighted Token Bucket Rate Limiting.
    Hyperliquid Limits (example): 1200 requests / minute.
    We will be conservative: capacity=1000, refill_rate=1000/60 per sec.
    """
    def __init__(self, capacity: float, refill_rate: float):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity
        self.last_update = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, weight: float = 1.0):
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self.last_update
            self.last_update = now
            
            # Refill
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
            
            if self.tokens < weight:
                # Need to wait
                deficit = weight - self.tokens
                wait_time = deficit / self.refill_rate
                # Add a small buffer/backoff
                logger.debug(f"Rate limit hit. Waiting {wait_time:.4f}s")
                await asyncio.sleep(wait_time)
                self.tokens = 0
            else:
                self.tokens -= weight

class HyperliquidClient:
    BASE_URL = "https://api.hyperliquid.xyz"
    
    def __init__(self):
        # 1200/min approx 20/sec. conservative w/ 15/sec
        self.rate_limiter = RateLimiter(capacity=50, refill_rate=15.0)
        self.client = httpx.AsyncClient(base_url=self.BASE_URL, timeout=30.0)

    async def _post(self, endpoint: str, payload: Dict[str, Any], weight: int = 1) -> Dict[str, Any]:
        retries = 3
        backoff = 1.0
        
        for i in range(retries):
            await self.rate_limiter.acquire(weight)
            try:
                response = await self.client.post(endpoint, json=payload)
                if response.status_code == 429:
                    logger.warning(f"429 Received. Backing off {backoff}s")
                    await asyncio.sleep(backoff)
                    backoff *= 2
                    continue
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as e:
                logger.error(f"HTTP Error {endpoint}: {e}")
                if i == retries - 1:
                    raise
                await asyncio.sleep(backoff)
                backoff *= 1.5
        raise httpx.RequestError(f"Failed to fetch {endpoint} after retries")

    async def get_meta(self) -> Dict[str, Any]:
        return await self._post("/info", {"type": "meta"}, weight=1)
        
    async def get_clearinghouse_state(self, address: str) -> Dict[str, Any]:
        return await self._post("/info", {"type": "clearinghouseState", "user": address}, weight=1)
        
    async def get_user_fills(self, address: str) -> List[Dict[str, Any]]:
        # Note: raw userFills gets all history? Or paginated?
        # The docs say userFills returns ALL fills for a user, but might be capped?
        # If capped, we might need userFillsByTime?
        # Let's start with userFills and switch to ByTime if needed.
        # Actually userFills is often truncated. userFillsByTime is safer.
        # But for MVP 'userFills' usually returns last 2000 or so.
        return await self._post("/info", {"type": "userFills", "user": address}, weight=5)

    async def get_user_fills_by_time(self, address: str, start_time: int) -> List[Dict[str, Any]]:
        # start_time is ms
        return await self._post("/info", {"type": "userFillsByTime", "user": address, "startTime": start_time}, weight=5)

    async def get_user_funding(self, address: str, start_time: int, end_time: Optional[int] = None) -> List[Dict[str, Any]]:
         payload = {
            "type": "userFunding", 
            "user": address, 
            "startTime": start_time
         }
         if end_time:
             payload["endTime"] = end_time
         return await self._post("/info", payload, weight=5)

    async def get_user_non_funding_ledger_updates(self, address: str, start_time: int) -> List[Dict[str, Any]]:
         return await self._post("/info", {
             "type": "userNonFundingLedgerUpdates", 
             "user": address, 
             "startTime": start_time
         }, weight=5)

    async def get_leaderboard(self) -> Dict[str, Any]:
        """
        Fetch the public leaderboard snapshot.
        Returns a dict with 'leaderboardRows' containing all timeframes.
        """
        # This is a different host, so we use a direct request or a separate client instance?
        # reusing httpx client with absolute URL overrides base_url
        url = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"
        
        # Rate limit? It's a static file/snapshot usually. 
        # But we should still be polite.
        await self.rate_limiter.acquire(weight=10)
        
        try:
            response = await self.client.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Failed to fetch leaderboard: {e}")
            raise

