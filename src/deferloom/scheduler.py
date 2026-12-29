"""The scheduler: polls the store, locks tasks, runs them."""
from __future__ import annotations

import asyncio
import concurrent.futures
import os
import threading
import time
from typing import Optional

from .core import get_spec
from .store import get_store

POLL_INTERVAL = 0.25


def _poll_interval_from_env(default: float = POLL_INTERVAL) -> float:
    """Poll interval from DEFERLOOM_POLL (seconds), with fallbacks."""
    raw = os.environ.get("DEFERLOOM_POLL")
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return value if value > 0 else default


class Scheduler:
    """Runs deferred tasks, either in-process or against a shared SQLite store.

    Sync task functions run in a worker thread; async ones run on the loop via
    `run_async()`.
    """

    def __init__(self, queue: str = "default", poll_interval: Optional[float] = None):
        self.queue = queue
        self.poll_interval = poll_interval if poll_interval is not None else _poll_interval_from_env()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="deferloom-worker", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=timeout)

    def _run(self) -> None:
        store = get_store()
        while not self._stop.is_set():
            task = store.claim_next(self.queue)
            if task is None:
                time.sleep(self.poll_interval)
                continue
            try:
                spec = get_spec(task.name)
                result = spec.fn(*task.args, **task.kwargs)
                if asyncio.iscoroutine(result):
                    result = asyncio.run(result)
                store.mark_done(task.id, result)
            except Exception as exc:  # noqa: BLE001
                store.mark_failed(task.id, repr(exc))


def wait_for_task(task_id: int, timeout: Optional[float] = None):
    """Block until task `task_id` reaches a terminal state; return its result."""
    store = get_store()
    deadline = None if timeout is None else time.monotonic() + timeout
    while True:
        task = store.get(task_id)
        if task is None:
            raise KeyError(task_id)
        if task.state in ("done", "failed", "dead"):
            if task.state == "done":
                import json
                return json.loads(task.result) if task.result else None
            raise RuntimeError(f"task {task_id} ended in state {task.state}: {task.error}")
        if deadline and time.monotonic() > deadline:
            raise TimeoutError(f"task {task_id} still {task.state} after {timeout}s")
        time.sleep(0.05)
