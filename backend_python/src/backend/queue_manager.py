"""In-memory priority task queue manager."""

from __future__ import annotations

import heapq
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

PRIORITY_MAP = {"high": 0, "normal": 1, "low": 2}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(order=True)
class QueueItem:
    priority: int
    seq: int
    task_id: str = field(compare=False)


class QueueManager:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._seq = 0
        self._heap: List[QueueItem] = []
        self._tasks: Dict[str, Dict[str, Any]] = {}
        self._activity: List[Dict[str, Any]] = []

    def _log(self, message: str, task_id: Optional[str] = None) -> None:
        entry = {"timestamp": utc_now(), "message": message, "task_id": task_id}
        self._activity.append(entry)
        if len(self._activity) > 200:
            self._activity = self._activity[-200:]

    def submit(
        self,
        name: str,
        task_type: str,
        payload: Optional[Dict[str, Any]] = None,
        priority: str = "normal",
    ) -> Dict[str, Any]:
        if not name:
            raise ValueError("Task name is required")
        if not task_type:
            raise ValueError("Task type is required")
        if payload is not None and not isinstance(payload, dict):
            raise ValueError("Invalid task payload")

        priority_key = (priority or "normal").lower()
        if priority_key not in PRIORITY_MAP:
            raise ValueError(f"Invalid priority: {priority}")

        task_id = str(uuid.uuid4())
        task = {
            "id": task_id,
            "name": name,
            "type": task_type,
            "payload": payload or {},
            "priority": priority_key,
            "status": "pending",
            "worker": None,
            "created": utc_now(),
            "started": None,
            "completed": None,
            "result": None,
            "error": None,
        }
        with self._lock:
            self._seq += 1
            heapq.heappush(
                self._heap,
                QueueItem(PRIORITY_MAP[priority_key], self._seq, task_id),
            )
            self._tasks[task_id] = task
            self._log(f"Task submitted: {name}", task_id)
        return dict(task)

    def claim_next(self, worker_name: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            while self._heap:
                item = heapq.heappop(self._heap)
                task = self._tasks.get(item.task_id)
                if task is None or task["status"] != "pending":
                    continue
                task["status"] = "running"
                task["worker"] = worker_name
                task["started"] = utc_now()
                self._log(f"Task assigned to {worker_name}", task["id"])
                self._log("Task processing", task["id"])
                return dict(task)
        return None

    def complete(self, task_id: str, result: Any) -> Optional[Dict[str, Any]]:
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return None
            task["status"] = "completed"
            task["result"] = result
            task["completed"] = utc_now()
            self._log("Task completed", task_id)
            return dict(task)

    def fail(self, task_id: str, error: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return None
            task["status"] = "failed"
            task["error"] = error
            task["completed"] = utc_now()
            self._log(f"Task execution failed: {error}", task_id)
            return dict(task)

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            task = self._tasks.get(task_id)
            return dict(task) if task else None

    def list_tasks(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [dict(t) for t in sorted(self._tasks.values(), key=lambda x: x["created"], reverse=True)]

    def status(self) -> Dict[str, int]:
        with self._lock:
            counts = {"pending": 0, "running": 0, "completed": 0, "failed": 0}
            for task in self._tasks.values():
                status = task["status"]
                if status in counts:
                    counts[status] += 1
            return counts

    def activity(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(reversed(self._activity[-50:]))


# Process-wide singleton used by API and workers
queue_manager = QueueManager()
