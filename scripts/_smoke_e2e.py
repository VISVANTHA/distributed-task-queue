import json
import time
import urllib.request


def http(method, url, body=None):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.status, json.loads(r.read().decode() or "{}")


print("health", http("GET", "http://127.0.0.1:18000/health")[1])
print("root", http("GET", "http://127.0.0.1:18000/")[1])
st, task = http(
    "POST",
    "http://127.0.0.1:18000/tasks",
    {
        "name": "Sample Task",
        "type": "computation",
        "payload": {"value": 10},
        "priority": "normal",
    },
)
print("submit", st, task["id"])
for _ in range(50):
    _, t = http("GET", f"http://127.0.0.1:18000/tasks/{task['id']}")
    if t["status"] in ("completed", "failed"):
        print("final", t["status"], t.get("result"))
        break
    time.sleep(0.1)
print("queue", http("GET", "http://127.0.0.1:18000/queue/status")[1])
print("workers", http("GET", "http://127.0.0.1:18000/workers")[1])
html = urllib.request.urlopen("http://127.0.0.1:18080/").read().decode()
print("dashboard", "Distributed Task Queue Dashboard" in html)
