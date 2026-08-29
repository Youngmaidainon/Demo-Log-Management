import urllib.request
import urllib.error
import json
import uuid
from datetime import datetime, timezone

URL = "http://localhost:8686" # Vector HTTP Sink
# Can also be "https://localhost/api/ingest"

payload = {
    "tenant": "demoA",
    "source": "custom_app",
    "event_type": "user_login",
    "@timestamp": datetime.now(timezone.utc).isoformat(),
    "severity": 3,
    "user": "test_user_01",
    "src_ip": "192.168.1.100",
    "action": "login",
    "event_hash": str(uuid.uuid4()),
    "raw": {"message": "User logged in successfully", "status": 200}
}

req = urllib.request.Request(
    URL,
    data=json.dumps(payload).encode('utf-8'),
    headers={'Content-Type': 'application/json', 'X-Vector-Token': 'super-secret-vector-token'},
    method='POST'
)

try:
    with urllib.request.urlopen(req) as response:
        print(f"✅ Posted log successfully. HTTP {response.getcode()}")
except urllib.error.URLError as e:
    print(f"❌ Failed to post log: {e}")
