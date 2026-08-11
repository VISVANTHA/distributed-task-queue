"""Background scheduler that ensures workers stay online and monitors the queue."""

from __future__ import annotations

import threading
import time
from typing import Optional

from .queue_manager import queue_manager
from .worker import WorkerPool, worker_pool


class Scheduler:
    def __init__(self, pool: Optional[WorkerPool] = None) -> None:
        self.pool = pool or worker_pool
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self.running = False

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self.pool.start()
        self._stop.clear()
        self.running = True
        self._thread = threading.Thread(target=self._loop, name="scheduler", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self.running = False
        self.pool.stop()
        if self._thread:
            self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while not self._stop.is_set():
            # Keep workers alive; restart if a worker thread died unexpectedly
            for worker in self.pool.workers:
                if worker.online and (worker._thread is None or not worker._thread.is_alive()):
                    worker.start()
            # Touch queue status so scheduler has observable work
            _ = queue_manager.status()
            time.sleep(0.25)


scheduler = Scheduler()
