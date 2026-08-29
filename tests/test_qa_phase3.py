import requests
import time
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
BASE_URL = "https://localhost/api"

def login(username, password):
    res = requests.post(f"{BASE_URL}/auth/login", json={"username": username, "password": password}, verify=False)
    if res.status_code == 200:
        return res.json()["access_token"]
    return None

def test_dashboard(token):
    print("\n--- Testing Dashboard ---")
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Summary (Top N)
    res = requests.get(f"{BASE_URL}/stats/summary", headers=headers, verify=False)
    print("Summary API:", res.status_code)
    if res.status_code == 200:
        data = res.json()
        print("Top Sources:", data.get("top_sources", [])[:2])
        print("Top Event Types:", data.get("top_event_types", [])[:2])
    
    # 2. Timeline
    res = requests.get(f"{BASE_URL}/stats/timeline", headers=headers, verify=False)
    print("Timeline API:", res.status_code)

def test_alerting(token):
    print("\n--- Testing Alerting ---")
    headers = {"Authorization": f"Bearer {token}"}
    
    rule_payload = {
        "name": "QA Test Alert",
        "description": "Test alert rule",
        "event_type": "TEST_ALERT_EVENT",
        "group_by_field": "source",
        "window_minutes": 5,
        "threshold": 1,
        "severity": 3,
        "enabled": True
    }
    res = requests.post(f"{BASE_URL}/alerts/rules", headers=headers, json=rule_payload, verify=False)
    print("Create Alert Rule:", res.status_code)
    
    if res.status_code == 201:
        # Trigger it
        payload = {
            "source": "evaluation",
            "tenant": "default",
            "message": "This is a TEST_ALERT_EVENT",
            "event_type": "TEST_ALERT_EVENT"
        }
        print("Triggering Alert...")
        res_ingest = requests.post(f"{BASE_URL}/ingest", headers=headers, json=payload, verify=False)
        print("Ingest:", res_ingest.status_code)
        
        # Wait for background evaluation
        print("Waiting for alert engine...")
        time.sleep(15)
        
        # Check alerts
        res_alerts = requests.get(f"{BASE_URL}/alerts", headers=headers, verify=False)
        print("List Alerts:", res_alerts.status_code)
        if res_alerts.status_code == 200:
            alerts = res_alerts.json()
            test_alerts = [a for a in alerts if a.get("rule_name") == "QA Test Alert"]
            print("Found QA Test Alerts:", len(test_alerts))

def test_rbac(admin_token):
    print("\n--- Testing RBAC Validation ---")
    # viewer_a should only see demoA tenant data.
    # viewer_b should only see demoB tenant data.
    viewer_a_token = login("viewer_a", "viewer")
    if not viewer_a_token:
        print("Could not login as viewer_a")
        return
        
    headers = {"Authorization": f"Bearer {viewer_a_token}"}
    # Try to access demoB data
    res = requests.get(f"{BASE_URL}/logs", headers=headers, params={"tenant": "demoB"}, verify=False)
    print("Viewer A fetching logs:", res.status_code)
    
    # Check if the tenant returned is only demoA or default?
    # Actually, viewer_a is assigned tenant "demoA". Let's check user info.
    res_me = requests.get(f"{BASE_URL}/auth/me", headers=headers, verify=False)
    if res_me.status_code == 200:
        print("Viewer A Info:", res_me.json())
        
    # Check logs for viewer A
    res_logs = requests.get(f"{BASE_URL}/logs", headers=headers, verify=False)
    if res_logs.status_code == 200:
        data = res_logs.json()
        print("Viewer A Total Logs:", data.get("total"))

if __name__ == "__main__":
    admin_token = login("admin", "admin")
    if admin_token:
        test_dashboard(admin_token)
        test_alerting(admin_token)
        test_rbac(admin_token)
    else:
        print("Failed to login as admin")
