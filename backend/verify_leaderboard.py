import requests
import json

try:
    print("Fetching Leaderboard...")
    res = requests.get("http://localhost:8000/metrics/leaderboard?timeframe=7D")
    if res.status_code == 200:
        data = res.json()
        print(f"Success! Got {len(data)} entries.")
        if len(data) > 0:
            print("Top Entry:", json.dumps(data[0], indent=2))
        else:
            print("Leaderboard empty - Backfill logic effective?")
    else:
        print(f"Failed: {res.status_code} {res.text}")
except Exception as e:
    print(f"Error: {e}")
