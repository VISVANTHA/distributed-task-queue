import time

from backend.queue_manager import QueueManager
from backend.task_processor import TaskProcessor
from backend.worker import Worker


def test_worker_processes_task():
    qm = QueueManager()
    worker = Worker("Worker 1", qm=qm, processor=TaskProcessor())
    worker.start()
    try:
        task = qm.submit("Sample Task", "computation", {"value": 5})
        deadline = time.time() + 5
        while time.time() < deadline:
            stored = qm.get_task(task["id"])
            if stored and stored["status"] == "completed":
                break
            time.sleep(0.05)
        stored = qm.get_task(task["id"])
        assert stored["status"] == "completed"
        assert stored["result"]["result"] == 25.0
        assert worker.state in {"IDLE", "COMPLETED"}
    finally:
        worker.stop()


def test_worker_failure_state():
    qm = QueueManager()
    worker = Worker("Worker 1", qm=qm, processor=TaskProcessor())
    worker.start()
    try:
        task = qm.submit("Fail", "fail", {"message": "boom"})
        deadline = time.time() + 5
        while time.time() < deadline:
            stored = qm.get_task(task["id"])
            if stored and stored["status"] == "failed":
                break
            time.sleep(0.05)
        stored = qm.get_task(task["id"])
        assert stored["status"] == "failed"
        assert "boom" in stored["error"]
    finally:
        worker.stop()
