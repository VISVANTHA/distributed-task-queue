"""Task processor that dispatches work to sample task handlers."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict

# Ensure repository root is importable for tasks.sample_tasks
ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tasks.sample_tasks import run_task  # noqa: E402


class TaskProcessor:
    def process(self, task_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return run_task(task_type, payload or {})


task_processor = TaskProcessor()
