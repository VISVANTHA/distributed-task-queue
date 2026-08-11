"""CLI for submitting and inspecting Distributed Task Queue tasks."""

from __future__ import annotations

import argparse
import json
import sys

from .queue_client import BackendUnavailableError, QueueClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dtq-cli", description="Distributed Task Queue CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    submit = sub.add_parser("submit", help="Submit a task")
    submit.add_argument("--name", required=True)
    submit.add_argument("--type", required=True, dest="task_type")
    submit.add_argument("--payload", default="{}")
    submit.add_argument("--priority", default="normal")

    status = sub.add_parser("status", help="Show queue status")
    status.add_argument("--task-id", default=None)

    sub.add_parser("health", help="Check backend health")
    sub.add_parser("workers", help="List workers")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    client = QueueClient()
    try:
        if args.command == "submit":
            payload = json.loads(args.payload)
            task = client.submit_task(args.name, args.task_type, payload, args.priority)
            print(json.dumps(task, indent=2))
            return 0
        if args.command == "status":
            if args.task_id:
                print(json.dumps(client.get_task(args.task_id), indent=2))
            else:
                print(json.dumps(client.queue_status(), indent=2))
            return 0
        if args.command == "health":
            print(json.dumps(client.health(), indent=2))
            return 0
        if args.command == "workers":
            print(json.dumps(client.workers(), indent=2))
            return 0
    except BackendUnavailableError:
        print("Backend unavailable", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(str(exc), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
