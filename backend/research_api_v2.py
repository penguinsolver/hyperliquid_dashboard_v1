
import requests
import json

def test_payload(payload):
    url = "https://api.hyperliquid.xyz/info"
    print(f"Testing payload: {json.dumps(payload)}...")
    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            print(f"SUCCESS!")
            print(json.dumps(resp.json())[:500])
        else:
            print(f"FAILED: {resp.status_code} - {resp.text}")
    except Exception as e:
        print(f"ERROR: {e}")
    print("-" * 20)

if __name__ == "__main__":
    # Permutations
    payloads = [
        {"type": "leaderboard"}, # Maybe default args work?
        {"type": "leaderboard", "window": "7d"}, # Failed before, but retry
        {"type": "leaderboard", "window": "30d"},
        {"type": "leaderboard", "period": "7d"},
        {"type": "leaderboard", "timeframe": "7d"},
        {"type": "leaderboard", "limit": 10},
        {"type": "leaderboard", "mode": "PnL"},
        # Maybe generic
        {"type": "search", "term": ""},
        # Maybe frontend usages
        {"type": "frontendOpenOrders", "user": "0x..."}, # invalid
        # Maybe refer to window as capitalized?
        {"type": "leaderboard", "window": "Window7d"},
        {"type": "leaderboard", "period": "Week"},
     ]
     
    for p in payloads:
         test_payload(p)

