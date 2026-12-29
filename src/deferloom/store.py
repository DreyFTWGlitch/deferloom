"""SQLite-backed task store."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from pathlib import Path
from typing import Optional

from .core import Task

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    args_json TEXT NOT NULL DEFAULT '[]',
    kwargs_json TEXT NOT NULL DEFAULT '{}',
    state TEXT NOT NULL DEFAULT 'pending',
    queue TEXT NOT NULL DEFAULT 'default',
    attempts INTEGER NOT NULL DEFAULT 0,
    run_at REAL NOT NULL,
    locked_by TEXT,
    result TEXT,
    error TEXT,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks(state, run_at);
"""

DEFAULT_PATH = Path.home() / ".deferloom" / "deferloom.db"

_store: Optional["Store"] = None
_lock = threading.Lock()


def get_store(path: Optional[str] = None) -> "Store":
    global _store
    with _lock:
        if _store is None or (path and _store.path != str(path)):
            _store = Store(path or os.environ.get("DEFERLOOM_DB", str(DEFAULT_PATH)))
        return _store


class Store:
    def __init__(self, path: str):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, check_same_thread=False, timeout=10)
        self._conn.execute('PRAGMA journal_mode=WAL')
        self._conn.row_factory = sqlite3.Row
        self._write_lock = threading.Lock()
        with self._write_lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    def insert(self, name: str, args_json: str, kwargs_json: str,
               run_at: float, queue: str = "default") -> Task:
        with self._write_lock:
            cur = self._conn.execute(
                "INSERT INTO tasks(name, args_json, kwargs_json, run_at, queue, updated_at)"
                " VALUES (?,?,?,?,?,?)",
                (name, args_json, kwargs_json, run_at, queue, time.time()),
            )
            self._conn.commit()
            return self.get(cur.lastrowid)

    def get(self, task_id: int) -> Optional[Task]:
        row = self._conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        return self._row_to_task(row) if row else None

    def claim_next(self, queue: str) -> Optional[Task]:
        now = time.time()
        with self._write_lock:
            row = self._conn.execute(
                "SELECT * FROM tasks WHERE state='pending' AND queue=? AND run_at<=?"
                " ORDER BY run_at LIMIT 1",
                (queue, now),
            ).fetchone()
            if row is None:
                return None
            self._conn.execute(
                "UPDATE tasks SET state='running', attempts=attempts+1, updated_at=?"
                " WHERE id=?",
                (now, row["id"]),
            )
            self._conn.commit()
            return self._row_to_task(self._conn.execute(
                "SELECT * FROM tasks WHERE id=?", (row["id"],)).fetchone())

    def mark_done(self, task_id: int, result) -> None:
        payload = json.dumps(result, default=str) if result is not None else None
        with self._write_lock:
            self._conn.execute(
                "UPDATE tasks SET state='done', result=?, updated_at=? WHERE id=?",
                (payload, time.time(), task_id),
            )
            self._conn.commit()

    def mark_failed(self, task_id: int, error: str) -> None:
        with self._write_lock:
            self._conn.execute(
                "UPDATE tasks SET state='failed', error=?, updated_at=? WHERE id=?",
                (error, time.time(), task_id),
            )
            self._conn.commit()

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> Task:
        return Task(
            id=row["id"],
            name=row["name"],
            args=tuple(json.loads(row["args_json"])),
            kwargs=json.loads(row["kwargs_json"]),
            state=row["state"],
            attempts=row["attempts"],
            run_at=row["run_at"],
            result=row["result"],
            error=row["error"],
        )

    def count_state(self, state: str) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE state=?", (state,)
        ).fetchone()
        return row[0]

    def prune(self, cutoff: float) -> int:
        with self._write_lock:
            cur = self._conn.execute(
                "DELETE FROM tasks WHERE state IN ('done','dead') AND updated_at<?",
                (cutoff,),
            )
            self._conn.commit()
            return cur.rowcount
