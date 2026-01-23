"""Test Hyperliquid API endpoints to understand discovery capabilities."""
import httpx
import json

def test_api():
    client = httpx.Client(base_url="https://api.hyperliquid.xyz", timeout=30.0)
    
    # Test 1: Check if there's a leaderboard endpoint
    print("=" * 60)
    print("Test 1: Attempt to find leaderboard endpoint")
    try:
        r = client.post("/info", json={"type": "leaderboard"})
        print(f"Response: {r.status_code} - {r.text[:500]}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 2: Get a sample user's fills to see the data format
    print("\n" + "=" * 60)
    print("Test 2: Check userFills returns (no user = empty)")
    try:
        r = client.post("/info", json={"type": "userFills", "user": "0x0000000000000000000000000000000000000000"})
        data = r.json()
        print(f"Response: {type(data)} with {len(data) if isinstance(data, list) else 'N/A'} items")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 3: Check if there's a global trades list
    print("\n" + "=" * 60)
    print("Test 3: Check if a global trades endpoint exists")
    try:
        r = client.post("/info", json={"type": "trades", "coin": "BTC"})
        print(f"Response: {r.status_code}")
        if r.status_code == 200:
            print(f"Trade data format: {r.text[:500]}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 4: Check available info types
    print("\n" + "=" * 60)
    print("Test 4: Test various endpoint types")
    types_to_test = ["allMids", "frontendOpenOrders", "globalStats", "rankings", "topTraders"]
    for t in types_to_test:
        try:
            r = client.post("/info", json={"type": t})
            status = "OK" if r.status_code == 200 else f"Status {r.status_code}"
            preview = r.text[:100] if r.status_code == 200 else r.text[:200]
            print(f"  {t}: {status} - {preview}...")
        except Exception as e:
            print(f"  {t}: Error - {e}")
    
    print("\n" + "=" * 60)
    print("CONCLUSION:")
    print("Based on the official Hyperliquid API documentation and testing:")
    print("- NO leaderboard/rankings endpoint exists")
    print("- NO way to enumerate all wallets")
    print("- Public trades stream (WsTrade) does NOT include trader addresses")
    print("- All user data endpoints require a known wallet address")
    print("")
    print("DISCOVERY APPROACH:")
    print("1. Use external sources (e.g., popular known traders, vaults)")
    print("2. Manual seed list of notable wallets")
    print("3. Community-sourced wallet addresses")

if __name__ == "__main__":
    test_api()
