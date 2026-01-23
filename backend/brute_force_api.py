
import requests
import json
import time

def test_payload(payload):
    url = "https://api.hyperliquid.xyz/info"
    try:
        resp = requests.post(url, json=payload, timeout=5)
        if resp.status_code == 200:
            print(f"SUCCESS! Payload: {json.dumps(payload)}")
            print(str(resp.json())[:200])
            return True
        elif resp.status_code != 422:
             print(f"Status {resp.status_code} for {payload}")
    except Exception:
        pass
    return False

if __name__ == "__main__":
    print("Starting Brute Force...")
    types = ["leaderboard", "leaderboardRows", "rankings", "topTraders", "stats", "explore", "referralLeaderboard"]
    windows = ["7d", "30d", "90d", "all", "1d", "1w", "1m", "3m", "AllTime", "ALL"]
    
    # Try combinations
    for t in types:
        # No args
        if test_payload({"type": t}): break
        
        # With window
        for w in windows:
            if test_payload({"type": t, "window": w}): break
            if test_payload({"type": t, "period": w}): break
            if test_payload({"type": t, "timeframe": w}): break
            
            # Capitalized window
            if test_payload({"type": t, "window": w.upper()}): break

    print("Done")
