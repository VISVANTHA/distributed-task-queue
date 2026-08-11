"""Worker pool with visible IDLE / PROCESSING / COMPLETED / FAILED states."""

from __future__ import annotations

import threading
import time
from typing import Any, Dict, List, Optional

from .queue_manager import QueueManager, queue_manager
from .task_processor import TaskProcessor, task_processor


class Worker:
    def __init__(
        self,
        name: str,
        qm: Optional[QueueManager] = None,
        processor: Optional[TaskProcessor] = None,
    ) -> None:
        self.name = name
        self.qm = qm or queue_manager
        self.processor = processor or task_processor
        self.state = "IDLE"
        self.current_task: Optional[str] = None
        self.last_error: Optional[str] = None
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self.online = False

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self.online = True
        self.state = "IDLE"
        self._thread = threading.Thread(target=self._loop, name=self.name, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self.online = False
        if self._thread:
            self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while not self._stop.is_set():
            task = self.qm.claim_next(self.name)
            if task is None:
                self.state = "IDLE"
                self.current_task = None
                time.sleep(0.05)
                continue
            self.state = "PROCESSING"
            self.current_task = task["id"]
            try:
                result = self.processor.process(task["type"], task.get("payload") or {})
                self.qm.complete(task["id"], result)
                self.state = "COMPLETED"
                time.sleep(0.02)
                self.state = "IDLE"
            except Exception as exc:  # noqa: BLE001 - surface task failures
                self.last_error = str(exc)
                self.qm.fail(task["id"], str(exc))
                self.state = "FAILED"
                time.sleep(0.02)
                self.state = "IDLE"
            finally:
                self.current_task = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "online": self.online,
            "state": self.state,
            "current_task": self.current_task,
            "last_error": self.last_error,
            "status_label": "ONLINE" if self.online else "OFFLINE",
        }


class WorkerPool:
    def __init__(self, count: int = 2) -> None:
        self.workers = [Worker(f"Worker {i}") for i in range(1, count + 1)]

    def start(self) -> None:
        for worker in self.workers:
            worker.start()

    def stop(self) -> None:
        for worker in self.workers:
            worker.stop()

    def list_workers(self) -> List[Dict[str, Any]]:
        return [w.to_dict() for w in self.workers]

    @property
    def available(self) -> int:
        return sum(1 for w in self.workers if w.online and w.state == "IDLE")


worker_pool = WorkerPool(2)
