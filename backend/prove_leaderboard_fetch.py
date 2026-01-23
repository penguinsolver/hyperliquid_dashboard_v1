
import requests
import json

URL = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"

def fetch_leaderboard():
    print(f"Fetching {URL}...")
    try:
        resp = requests.get(URL, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        
        print(f"Response Type: {type(data)}")
        
        if isinstance(data, dict):
            print(f"Keys: {list(data.keys())}")
            
            # Explore the structure
            if 'leaderboardRows' in data:
                rows = data['leaderboardRows']
                print(f"Number of rows: {len(rows)}")
                if len(rows) > 0:
                    print("Sample Row 0:")
                    print(json.dumps(rows[0], indent=2))
            
            # Check for window-specific data
            # Often these dumps have 'window' field in the row OR nested keys
            
        elif isinstance(data, list):
            print(f"List length: {len(data)}")
            if len(data) > 0:
                print("Sample Item 0:")
                print(json.dumps(data[0], indent=2))
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    fetch_leaderboard()
