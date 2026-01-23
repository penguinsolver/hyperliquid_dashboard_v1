
import requests
import json

def test_leaderboard(window):
    url = "https://api.hyperliquid.xyz/info"
    payload = {
        "type": "leaderboard",
        "window": window
    }
    print(f"Testing window: {window}...")
    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            # It might be a list of dicts, or a dict with rows
            if isinstance(data, list):
                print(f"SUCCESS. Type: List. Length: {len(data)}")
                if len(data) > 0:
                    print("Sample:", data[0])
            elif isinstance(data, dict):
                 print(f"SUCCESS. Type: Dict. Keys: {data.keys()}")
            else:
                print(f"Unknown type: {type(data)}")
        else:
            print(f"FAILED: {resp.status_code} - {resp.text}")
    except Exception as e:
        print(f"ERROR: {e}")
    print("-" * 20)

if __name__ == "__main__":
    for w in ["7d", "30d", "90d", "all", "AllTime", "DT"]: # trying various guesses
        test_leaderboard(w)
