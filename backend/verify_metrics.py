import requests
import json

TEST_WALLET = "0xd83516572789f1c782c8298efce58a5600318fd7" # The active one

try:
    print(f"Fetching metrics for {TEST_WALLET}...")
    res = requests.get(f"http://localhost:8000/metrics/{TEST_WALLET}/metrics")
    if res.status_code == 200:
        data = res.json()
        print(f"Success! Got {len(data)} daily records.")
        if len(data) > 0:
            print("Latest Record:", json.dumps(data[0], indent=2))
        else:
            print("Response empty - maybe worker hasn't processed metrics yet?")
    else:
        print(f"Failed: {res.status_code} {res.text}")
except Exception as e:
    print(f"Error: {e}")
