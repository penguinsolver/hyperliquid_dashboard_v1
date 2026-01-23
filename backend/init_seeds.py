import httpx
import json

def init_seeds():
    try:
        # Initialize
        print("Initializing seeds...")
        r = httpx.post("http://localhost:8000/discovery/initialize-seeds", timeout=10)
        print(f"Init Response: {r.status_code} {r.text}")
        
        # Check stats
        print("\nChecking stats...")
        r = httpx.get("http://localhost:8000/discovery/stats", timeout=10)
        print(f"Stats: {json.dumps(r.json(), indent=2)}")
        
        # Check candidates list
        print("\nChecking candidates list...")
        r = httpx.get("http://localhost:8000/discovery/candidates", timeout=10)

        candidates = r.json()
        print(f"Found {len(candidates)} candidates.")
        if candidates:
            print(f"Sample: {json.dumps(candidates[0], indent=2)}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    init_seeds()
