"""Sample task handlers used by the task processor."""

from __future__ import annotations

import time
from typing import Any, Dict


def computation(payload: Dict[str, Any]) -> Dict[str, Any]:
    value = payload.get("value", 0)
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid payload value: {value}") from exc
    # Simulate work
    time.sleep(0.15)
    result = number * number
    return {"input": number, "result": result, "operation": "square"}


def echo(payload: Dict[str, Any]) -> Dict[str, Any]:
    time.sleep(0.05)
    return {"echo": payload}


def fail(payload: Dict[str, Any]) -> Dict[str, Any]:
    message = payload.get("message", "Intentional task failure")
    raise RuntimeError(str(message))


HANDLERS = {
    "computation": computation,
    "echo": echo,
    "fail": fail,
}


def run_task(task_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    handler = HANDLERS.get(task_type)
    if handler is None:
        raise ValueError(f"Unknown task type: {task_type}")
    return handler(payload or {})
