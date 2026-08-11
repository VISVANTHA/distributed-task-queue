#!/usr/bin/env python3
"""End-to-end validation against a running Distributed Task Queue stack."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from scripts.version_utils import find_python, get_expected_versions  # noqa: E402


def http_json(method: str, url: str, body=None):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310
        raw = resp.read().decode("utf-8")
        return resp.status, json.loads(raw) if raw else {}


def wait_task(base: str, task_id: str, timeout: float = 20.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        _, task = http_json("GET", f"{base}/tasks/{task_id}")
        if task.get("status") in {"completed", "failed"}:
            return task
        time.sleep(0.1)
    raise TimeoutError(f"Task {task_id} did not finish")


def main() -> int:
    expected = get_expected_versions()
    fe = find_python(expected["fe"])
    be = find_python(expected["be"])
    assert fe and be, "Interpreters missing"
    print(f"Step 1 Version Validation: FE={expected['fe']} BE={expected['be']} PASS")

    fe_dist = ROOT / "frontend_python" / "dist"
    be_dist = ROOT / "backend_python" / "dist"
    assert fe_dist.exists() and any(fe_dist.iterdir()), "Frontend build missing"
    assert be_dist.exists() and any(be_dist.iterdir()), "Backend build missing"
    print("Step 2 Frontend Build: PASS")
    print("Step 3 Backend Build: PASS")

    backend = os.environ.get("DTQ_BACKEND_URL", "http://127.0.0.1:18000").rstrip("/")
    frontend = os.environ.get("DTQ_FRONTEND_URL", "http://127.0.0.1:18080").rstrip("/")

    # Start stack if not already up (unless caller requires a pre-started stack)
    started = None
    require_running = os.environ.get("DTQ_E2E_REQUIRE_RUNNING") == "1"
    try:
        http_json("GET", f"{backend}/health")
        print("Stack already running")
    except Exception:
        if require_running:
            raise SystemExit("Expected a running stack for E2E, but /health is unreachable")
        env = os.environ.copy()
        env["DTQ_BACKEND_URL"] = backend
        started = subprocess.Popen(
            [sys.executable, str(ROOT / "run_distributed_queue.py")],
            cwd=str(ROOT),
            env=env,
        )
        deadline = time.time() + 90
        while time.time() < deadline:
            try:
                http_json("GET", f"{backend}/health")
                break
            except Exception:
                time.sleep(0.5)
        else:
            raise SystemExit("Failed to start application")

    try:
        status, health = http_json("GET", f"{backend}/health")
        assert status == 200 and health.get("status") == "ok"
        print("Step 13 API /health: PASS")

        status, root = http_json("GET", f"{backend}/")
        assert root.get("application") == "Distributed Task Queue", root
        print("Step 13 API /: PASS")

        # Dashboard
        html = ""
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                req = urllib.request.Request(frontend + "/")
                with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310
                    html = resp.read().decode("utf-8", errors="ignore")
                if "Distributed Task Queue Dashboard" in html:
                    break
            except Exception:
                time.sleep(0.5)
        if "Distributed Task Queue Dashboard" not in html:
            raise AssertionError(f"Dashboard HTML missing expected title. Got: {html[:300]!r}")
        print("Step 6 Dashboard: PASS")
        print("Step 7 Backend Connection: PASS")

        status, created = http_json(
            "POST",
            f"{backend}/tasks",
            {
                "name": "Sample Task",
                "type": "computation",
                "payload": {"value": 10},
                "priority": "normal",
            },
        )
        assert status == 201
        task_id = created["id"]
        print("Step 8 Submit Task: PASS")

        task = wait_task(backend, task_id)
        assert task["status"] == "completed"
        assert task["result"]["result"] == 100.0
        print("Step 9-12 Queue/Worker/Result: PASS")

        _, queue = http_json("GET", f"{backend}/queue/status")
        _, workers = http_json("GET", f"{backend}/workers")
        assert "pending" in queue
        assert len(workers.get("workers", [])) >= 1
        print("Step 13 API /tasks /queue/status /workers: PASS")

        print()
        print("E2E: PASS")
        print(f"Frontend URL: {frontend}/")
        print(f"Backend API: {backend}/")
        print(f"Health: {backend}/health")
        return 0
    finally:
        if started is not None:
            started.terminate()
            try:
                started.wait(timeout=5)
            except Exception:
                started.kill()


if __name__ == "__main__":
    raise SystemExit(main())
