
import requests
import json
import time

URL = "https://api.hyperliquid.xyz/info"

def test(payload):
    try:
        resp = requests.post(URL, json=payload, timeout=5)
        if resp.status_code == 200:
            print(f"SUCCESS! {json.dumps(payload)}")
            print(resp.text[:300])
            return True
        elif resp.status_code != 422:
            print(f"Status {resp.status_code}: {json.dumps(payload)}")
    except:
        pass
    return False

def run_checks():
    print("Starting Advanced Brute Force...")
    
    # 1. Standard windows
    windows = ["7d", "30d", "90d", "all", "AllTime"]
    
    # 2. Nested permutations
    for w in windows:
        # Flat
        if test({"type": "leaderboard", "window": w}): break
        if test({"type": "leaderboard", "timeframe": w}): break
        if test({"type": "leaderboard", "period": w}): break
        
        # Nested in "check" or "req" (common in some APIs)
        if test({"type": "leaderboard", "req": {"window": w}}): break
        if test({"type": "leaderboard", "args": {"window": w}}): break
        
        # CamelCase
        if test({"type": "leaderboard", "window": w.upper()}): break
        
    # 3. Alternative Types
    alts = ["leaderboard2", "explore", "topTraders", "rankings"]
    for a in alts:
        if test({"type": a}): break
        if test({"type": a, "window": "7d"}): break

if __name__ == "__main__":
    run_checks()
