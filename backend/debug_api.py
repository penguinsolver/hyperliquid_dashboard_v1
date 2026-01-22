import asyncio
from app.services.hyperliquid_client import HyperliquidClient
import logging

logging.basicConfig(level=logging.INFO)

async def test():
    client = HyperliquidClient()
    addr = "0xd83516572789f1c782c8298efce58a5600318fd7"
    
    print("Testing userFunding...")
    try:
        res = await client.get_user_funding(addr, 0)
        print(f"Funding: OK, got {len(res)} items")
    except Exception as e:
        print(f"Funding Failed: {e}")

    print("Testing userNonFundingLedgerUpdates...")
    try:
        res = await client.get_user_non_funding_ledger_updates(addr, 0)
        print(f"Ledger: OK, got {len(res)} items")
    except Exception as e:
        print(f"Ledger Failed: {e}")

if __name__ == "__main__":
    asyncio.run(test())
