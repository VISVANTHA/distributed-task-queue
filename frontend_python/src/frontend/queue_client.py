"""HTTP client for communicating with the backend API."""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

import httpx


class BackendUnavailableError(RuntimeError):
    """Raised when the backend cannot be reached."""


class QueueClient:
    def __init__(self, base_url: Optional[str] = None, timeout: float = 5.0) -> None:
        self.base_url = (base_url or os.environ.get("DTQ_BACKEND_URL") or "http://127.0.0.1:18000").rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise BackendUnavailableError("Backend unavailable") from exc

        if response.status_code >= 400:
            detail = response.text
            try:
                detail = response.json().get("detail", detail)
            except Exception:
                pass
            raise RuntimeError(f"API failure: {detail}")
        if response.status_code == 204:
            return None
        return response.json()

    def health(self) -> Dict[str, Any]:
        return self._request("GET", "/health")

    def root(self) -> Dict[str, Any]:
        return self._request("GET", "/")

    def list_tasks(self) -> Dict[str, Any]:
        return self._request("GET", "/tasks")

    def get_task(self, task_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/tasks/{task_id}")

    def submit_task(
        self,
        name: str,
        task_type: str,
        payload: Optional[Dict[str, Any]] = None,
        priority: str = "normal",
    ) -> Dict[str, Any]:
        body = {
            "name": name,
            "type": task_type,
            "payload": payload or {},
            "priority": priority,
        }
        return self._request("POST", "/tasks", json=body)

    def queue_status(self) -> Dict[str, Any]:
        return self._request("GET", "/queue/status")

    def workers(self) -> Dict[str, Any]:
        return self._request("GET", "/workers")

    def activity(self) -> Dict[str, Any]:
        return self._request("GET", "/activity")

    def is_connected(self) -> bool:
        try:
            self.health()
            return True
        except Exception:
            return False
