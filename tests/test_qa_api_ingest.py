import requests
import time

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost/api"

def get_token():
    res = requests.post(f"{BASE_URL}/auth/login", json={"username": "admin", "password": "admin"}, verify=False)
    res.raise_for_status()
    return res.json()["access_token"]

def send_api_log(token: str):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "source": "evaluation",
        "tenant": "default",
        "message": "TEST_API_INGEST"
    }
    # Wait, the API might require a list or specific format. Let's send a single dict first.
    # The instructions say: POST /ingest
    res = requests.post(f"{BASE_URL}/ingest", headers=headers, json=payload, verify=False)
    print("Ingest Response:", res.status_code, res.text)
    res.raise_for_status()

def check_search(token: str, query: str):
    headers = {"Authorization": f"Bearer {token}"}
    for i in range(10):
        res = requests.get(f"{BASE_URL}/logs", headers=headers, params={"q": query}, verify=False)
        if res.status_code == 200:
            data = res.json()
            if data.get("total", 0) > 0 or len(data.get("results", [])) > 0:
                print(f"Found {len(data.get('results', []))} results for query '{query}'")
                print("Data:", data)
                return data
        time.sleep(2)
    print(f"No results found for {query} after 20 seconds.")
    return None

if __name__ == "__main__":
    token = get_token()
    print("Obtained token")
    
    print("Sending API Log...")
    send_api_log(token)
    
    print("Searching for API Log...")
    check_search(token, "TEST_API_INGEST")

