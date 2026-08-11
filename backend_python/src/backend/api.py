"""FastAPI backend for the Distributed Task Queue."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .queue_manager import queue_manager
from .scheduler import scheduler
from .worker import worker_pool

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from scripts.version_utils import get_expected_versions
except Exception:  # pragma: no cover
    def get_expected_versions():  # type: ignore
        cfg_path = ROOT / "version_config.json"
        with open(cfg_path, encoding="utf-8") as fh:
            cfg = json.load(fh)
        return {
            "branch": cfg.get("branch", "unknown"),
            "fe": str(cfg["frontend_python"]),
            "be": str(cfg["backend_python"]),
        }


class TaskCreate(BaseModel):
    name: str = Field(..., min_length=1)
    type: str = Field(..., min_length=1)
    payload: Optional[Dict[str, Any]] = None
    priority: str = "normal"


def create_app() -> FastAPI:
    app = FastAPI(title="Distributed Task Queue", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def _startup() -> None:
        scheduler.start()

    @app.on_event("shutdown")
    def _shutdown() -> None:
        scheduler.stop()

    @app.get("/")
    def root() -> Dict[str, Any]:
        versions = get_expected_versions()
        return {
            "application": "Distributed Task Queue",
            "status": "running",
            "frontend_python": versions["fe"],
            "backend_python": versions["be"],
            "branch": versions["branch"],
        }

    @app.get("/health")
    def health() -> Dict[str, Any]:
        versions = get_expected_versions()
        return {
            "status": "ok",
            "backend": "connected",
            "workers_online": sum(1 for w in worker_pool.workers if w.online),
            "frontend_python": versions["fe"],
            "backend_python": versions["be"],
            "branch": versions["branch"],
        }

    @app.get("/tasks")
    def list_tasks() -> Dict[str, Any]:
        return {"tasks": queue_manager.list_tasks()}

    @app.post("/tasks", status_code=201)
    def create_task(body: TaskCreate) -> Dict[str, Any]:
        try:
            task = queue_manager.submit(
                name=body.name,
                task_type=body.type,
                payload=body.payload,
                priority=body.priority,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return task

    @app.get("/tasks/{task_id}")
    def get_task(task_id: str) -> Dict[str, Any]:
        task = queue_manager.get_task(task_id)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.get("/queue/status")
    def queue_status() -> Dict[str, Any]:
        counts = queue_manager.status()
        return {
            "pending": counts["pending"],
            "running": counts["running"],
            "completed": counts["completed"],
            "failed": counts["failed"],
            "workers_available": worker_pool.available,
            "workers_online": sum(1 for w in worker_pool.workers if w.online),
        }

    @app.get("/workers")
    def workers() -> Dict[str, Any]:
        return {"workers": worker_pool.list_workers()}

    @app.get("/activity")
    def activity() -> Dict[str, Any]:
        return {"activity": queue_manager.activity()}

    return app


app = create_app()


def main() -> None:
    import uvicorn

    host = os.environ.get("DTQ_BACKEND_HOST", "127.0.0.1")
    port = int(os.environ.get("DTQ_BACKEND_PORT", "18000"))
    uvicorn.run("backend.api:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
