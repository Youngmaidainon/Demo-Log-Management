import requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
token = requests.post('https://localhost/api/auth/login', json={'username': 'admin', 'password': 'admin'}, verify=False).json()['access_token']
r = requests.get('https://localhost/api/logs', headers={'Authorization': f'Bearer {token}'}, params={'page_size': 100}, verify=False)
logs = r.json().get('results', [])
for l in logs:
    print(f"{l['source']}: {l['event_type']} -> {l['action']} | user: {l['user']}")
