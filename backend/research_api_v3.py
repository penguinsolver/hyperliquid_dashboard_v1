
import requests
import json

def test_headers():
    url = "https://api.hyperliquid.xyz/info"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Content-Type": "application/json",
        "Origin": "https://app.hyperliquid.xyz",
        "Referer": "https://app.hyperliquid.xyz/"
    }
    
    # Try the most logical payload again
    payload = {"type": "leaderboard", "window": "7d"}
    
    print(f"Testing with headers: {json.dumps(payload)}")
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            print("SUCCESS")
            print(str(resp.json())[:500])
        else:
            print(f"Text: {resp.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_headers()
