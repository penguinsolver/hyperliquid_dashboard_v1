"""Test Hyperliquid vault and other endpoints for discovery."""
import httpx
import json

def test_vault_api():
    client = httpx.Client(base_url="https://api.hyperliquid.xyz", timeout=30.0)
    
    # Test 1: Check vaults endpoint
    print("=" * 60)
    print("Test 1: Check if there's a vaults list endpoint")
    types_to_test = ["allVaults", "vaults", "vaultsList", "popularVaults", "vaultSummaries"]
    for t in types_to_test:
        try:
            r = client.post("/info", json={"type": t})
            status = "OK" if r.status_code == 200 else f"Status {r.status_code}"
            preview = r.text[:200] if r.status_code == 200 else ""
            print(f"  {t}: {status}")
            if r.status_code == 200:
                print(f"    Preview: {preview}...")
        except Exception as e:
            print(f"  {t}: Error - {e}")
    
    # Test 2: Check if userFills on zero address gives us any trades
    print("\n" + "=" * 60)
    print("Test 2: Sample userFills from zero address")
    try:
        r = client.post("/info", json={"type": "userFills", "user": "0x0000000000000000000000000000000000000000"})
        data = r.json()
        if data:
            print(f"Got {len(data)} fills. First fill keys: {data[0].keys() if data else 'N/A'}")
            print(f"First fill: {json.dumps(data[0], indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 3: Check globalStats for context
    print("\n" + "=" * 60)
    print("Test 3: Get globalStats for context")
    try:
        r = client.post("/info", json={"type": "globalStats"})
        if r.status_code == 200:
            print(f"Global Stats: {json.dumps(r.json(), indent=2)}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_vault_api()
