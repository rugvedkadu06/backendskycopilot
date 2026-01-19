import urllib.request
import urllib.parse
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def make_request(endpoint, method="GET", data=None):
    url = f"{BASE_URL}{endpoint}"
    if data:
        data_bytes = json.dumps(data).encode('utf-8')
        req = urllib.request.Request(url, data=data_bytes, method=method)
        req.add_header('Content-Type', 'application/json')
    else:
        req = urllib.request.Request(url, method=method)
    
    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode())
    except Exception as e:
        print(f"Request failed: {e}")
        return None

def test_custom_delay():
    print("1. Seeding Data...")
    make_request("/seed")
    
    # Get flights
    data = make_request("/data")
    if not data: return
    flights = data['flights']
    
    target_flight = flights[0]
    print(f"Target Flight: {target_flight['flightNumber']}")
    
    # Simulate Disruption to trigger Heal options
    print("2. Simulating Generic Delay...")
    make_request("/simulate", "POST", {
        "type": "Weather",
        "subType": "Fog",
        "flight_id": target_flight["_id"]
    })
    
    # Get Heal Options
    print("3. Getting Heal Options...")
    heal_res = make_request("/heal", "POST", {"mode": "MANUAL"})
    options = heal_res.get("options", [])
    
    # Check for Custom Delay Option
    custom_opt = None
    for opt in options:
        if opt['id'] == 'OPT_DELAY_MANUAL':
            custom_opt = opt
            break
            
    if not custom_opt:
        print("FAIL: Custom Delay Option not found.")
        print([o['id'] for o in options])
        return

    print("FOUND CUSTOM DELAY OPTION")
    
    # Execute Custom Delay (Frontend logic simulation)
    # Frontend changes action_type to DELAY_APPLY and adds minutes
    print("4. Executing Custom Delay (123 mins)...")
    payload = custom_opt['payload']
    payload['minutes'] = 123
    
    final_opt = custom_opt.copy()
    final_opt['action_type'] = 'DELAY_APPLY'
    final_opt['payload'] = payload
    final_opt['title'] = "Custom Operator Delay"
    
    resolve_res = make_request("/resolve", "POST", {"option": final_opt})
    print("Resolve Status:", resolve_res)
    
    # Verify
    print("5. Verifying...")
    time.sleep(1)
    data = make_request("/data")
    flights_map = {f['_id']: f for f in data['flights']}
    f_doc = flights_map[target_flight['_id']]
    
    print(f"New Status: {f_doc['status']}")
    print(f"Delay Minutes: {f_doc.get('delayMinutes')}")
    print(f"Delay Reason: {f_doc.get('delayReason')}")
    
    if f_doc.get('delayMinutes') == 123:
        print("SUCCESS: Custom delay applied.")
    else:
        print("FAIL: Custom delay mismatch.")

if __name__ == "__main__":
    test_custom_delay()
