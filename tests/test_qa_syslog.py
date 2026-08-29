import socket
import json
import time
import requests

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://localhost/api"

# 1. Login
def get_token():
    res = requests.post(f"{BASE_URL}/auth/login", json={"username": "admin", "password": "admin"}, verify=False)
    res.raise_for_status()
    return res.json()["access_token"]

def send_syslog(message: str):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.sendto(message.encode("utf-8"), ("127.0.0.1", 5140))
    print(f"Sent Syslog: {message}")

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
    
    # Test Syslog
    syslog_msg = "<134>TEST_SYSLOG_EVALUATION"
    send_syslog(syslog_msg)
    
    # Check
    print("Searching for Syslog...")
    check_search(token, "TEST_SYSLOG_EVALUATION")

