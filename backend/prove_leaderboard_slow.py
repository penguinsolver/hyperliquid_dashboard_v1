
import requests
import json
import time

URL = "https://api.hyperliquid.xyz/info"

def test(payload):
    print(f"Testing {json.dumps(payload)}...")
    try:
        resp = requests.post(URL, json=payload, timeout=10)
        if resp.status_code == 200:
            print(f"SUCCESS! {json.dumps(payload)}")
            print(resp.text[:300])
            return True
        elif resp.status_code == 429:
            print("429 Too Many Requests - Waiting 20s...")
            time.sleep(20)
        else:
            print(f"Status {resp.status_code}: {resp.text[:100]}")
    except Exception as e:
        print(f"Error: {e}")
    
    time.sleep(5)
    return False

if __name__ == "__main__":
    payloads = [
         # Most likely candidates
        {"type": "leaderboard", "window": "7d"},
        {"type": "leaderboard", "window": "30d"},
        {"type": "leaderboard", "window": "all"},
        
        # Variations found in other projects
        {"type": "leaderboardRows", "window": "7d"},
        {"type": "globalLeaderboard", "window": "7d"},
        {"type": "referralLeaderboard", "window": "7d"},
        
        # Empty
        {"type": "leaderboard"},
        
        # Nested
        {"type": "leaderboard", "req": {"window": "7d"}},
    ]
    
    for p in payloads:
        if test(p):
            break
