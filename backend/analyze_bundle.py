
import requests
import re

url = "https://app.hyperliquid.xyz/static/js/main.821af367.js"
print(f"Fetching {url}...")
resp = requests.get(url)
content = resp.text

# Search for "Leaderboard" (UI string)
indices = [m.start() for m in re.finditer("Leaderboard", content)]
print(f"Found 'Leaderboard' at {len(indices)} locations.")
for i in indices[:3]:
    ctx = content[i-200:i+200]
    print(f"--- Context {i} ---")
    print(ctx)

# Search for "window" parameter
indices = [m.start() for m in re.finditer("window", content)]
print(f"Found 'window' at {len(indices)} locations.")
for i in indices[:3]:
    ctx = content[i-100:i+100]
    print(f"--- Context {i} ---")
    print(ctx)
