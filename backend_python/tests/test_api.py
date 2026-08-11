from fastapi.testclient import TestClient

from backend.api import create_app
from backend.scheduler import scheduler


def setup_module(_module):
    scheduler.start()


def teardown_module(_module):
    scheduler.stop()


def test_root_and_health():
    client = TestClient(create_app())
    root = client.get("/")
    assert root.status_code == 200
    data = root.json()
    assert data["application"] == "Distributed Task Queue"
    assert "frontend_python" in data
    assert "backend_python" in data

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"


def test_task_lifecycle():
    client = TestClient(create_app())
    created = client.post(
        "/tasks",
        json={"name": "Sample Task", "type": "computation", "payload": {"value": 10}, "priority": "normal"},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    import time

    deadline = time.time() + 5
    while time.time() < deadline:
        got = client.get(f"/tasks/{task_id}")
        if got.json()["status"] == "completed":
            break
        time.sleep(0.05)

    got = client.get(f"/tasks/{task_id}")
    assert got.status_code == 200
    assert got.json()["status"] == "completed"
    assert got.json()["result"]["result"] == 100.0

    queue = client.get("/queue/status")
    assert queue.status_code == 200
    assert "pending" in queue.json()

    workers = client.get("/workers")
    assert workers.status_code == 200
    assert len(workers.json()["workers"]) >= 1


def test_invalid_payload():
    client = TestClient(create_app())
    bad = client.post("/tasks", json={"name": "", "type": "computation"})
    assert bad.status_code == 422
