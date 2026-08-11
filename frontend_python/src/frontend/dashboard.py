"""Simple Python text dashboard for the Distributed Task Queue."""

from __future__ import annotations

import json
import sys
import time

from .queue_client import BackendUnavailableError, QueueClient


def render(client: QueueClient) -> str:
    lines = ["=" * 50, "Distributed Task Queue Dashboard", "=" * 50]
    try:
        root = client.root()
        health = client.health()
        status = client.queue_status()
        workers = client.workers().get("workers", [])
        tasks = client.list_tasks().get("tasks", [])[:10]
        lines.append(f"Branch: {root.get('branch')}")
        lines.append(f"Frontend Python: {root.get('frontend_python')}")
        lines.append(f"Backend Python: {root.get('backend_python')}")
        lines.append(f"Backend: {'Connected' if health.get('status') == 'ok' else 'Unavailable'}")
        lines.append(
            "Queue: pending={pending} running={running} completed={completed} failed={failed}".format(
                **status
            )
        )
        lines.append("Workers:")
        for worker in workers:
            lines.append(
                f"  {worker['name']}  {worker['status_label']}  {worker['state']}"
            )
        lines.append("Recent tasks:")
        for task in tasks:
            lines.append(f"  {task['id'][:8]}  {task['name']}  {task['status']}")
    except BackendUnavailableError:
        lines.append("Backend unavailable")
    except Exception as exc:  # noqa: BLE001
        lines.append(f"Dashboard error: {exc}")
    return "\n".join(lines)


def main(argv=None) -> int:
    watch = "--watch" in (argv or sys.argv[1:])
    client = QueueClient()
    while True:
        print(render(client))
        if not watch:
            return 0
        time.sleep(2)


if __name__ == "__main__":
    raise SystemExit(main())
