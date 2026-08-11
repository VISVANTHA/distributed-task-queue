from backend.queue_manager import QueueManager


def test_submit_and_claim():
    qm = QueueManager()
    task = qm.submit("Sample Task", "computation", {"value": 10}, "normal")
    assert task["status"] == "pending"
    claimed = qm.claim_next("Worker 1")
    assert claimed is not None
    assert claimed["id"] == task["id"]
    assert claimed["status"] == "running"
    assert claimed["worker"] == "Worker 1"


def test_priority_order():
    qm = QueueManager()
    low = qm.submit("Low", "echo", {}, "low")
    high = qm.submit("High", "echo", {}, "high")
    first = qm.claim_next("Worker 1")
    assert first["id"] == high["id"]
    second = qm.claim_next("Worker 1")
    assert second["id"] == low["id"]


def test_complete_and_status():
    qm = QueueManager()
    task = qm.submit("Sample", "computation", {"value": 2})
    qm.claim_next("Worker 1")
    qm.complete(task["id"], {"result": 4})
    status = qm.status()
    assert status["completed"] == 1
    stored = qm.get_task(task["id"])
    assert stored["result"]["result"] == 4
