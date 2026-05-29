"""
TaskQueue — Autonomous task scheduling and background execution.
"""

from __future__ import annotations

import time, uuid, logging, threading
from enum import Enum
from typing import Callable, Optional, Any
from collections import deque
from datetime import datetime, timezone
from pydantic import BaseModel, Field

logger = logging.getLogger("agent.tasks")


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str
    query: str
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    result: Optional[str] = None
    error: Optional[str] = None
    priority: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class TaskQueue:
    """Priority task queue with background worker support."""

    def __init__(self):
        self._queue: deque[Task] = deque()
        self._completed: list[Task] = []
        self._running: Optional[Task] = None
        self._worker: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._executor: Optional[Callable] = None

    def set_executor(self, executor: Callable) -> None:
        self._executor = executor

    def enqueue(self, name: str, query: str, priority: int = 0, **meta) -> Task:
        task = Task(name=name, query=query, priority=priority, metadata=meta)
        self._queue.append(task)
        self._queue = deque(sorted(self._queue, key=lambda t: -t.priority))
        logger.info(f"Enqueued: {task.id} — {name}")
        return task

    def process_next(self) -> Optional[Task]:
        if not self._queue or not self._executor:
            return None
        task = self._queue.popleft()
        task.status = TaskStatus.RUNNING
        self._running = task
        try:
            result = self._executor(task.query)
            task.result = str(result) if result else "No result"
            task.status = TaskStatus.COMPLETED
        except Exception as e:
            task.error = str(e)
            task.status = TaskStatus.FAILED
        task.completed_at = datetime.now(timezone.utc)
        self._running = None
        self._completed.append(task)
        return task

    def process_all(self) -> list[Task]:
        results = []
        while self._queue:
            t = self.process_next()
            if t:
                results.append(t)
        return results

    def start_worker(self) -> None:
        if self._worker and self._worker.is_alive():
            return
        self._stop.clear()
        self._worker = threading.Thread(target=self._loop, daemon=True)
        self._worker.start()

    def stop_worker(self) -> None:
        self._stop.set()
        if self._worker:
            self._worker.join(timeout=5)

    def _loop(self) -> None:
        while not self._stop.is_set():
            if self._queue:
                self.process_next()
            else:
                time.sleep(0.5)

    def get_status(self) -> dict:
        return {
            "pending": len(self._queue),
            "running": self._running.name if self._running else None,
            "completed": len(self._completed),
            "failed": sum(1 for t in self._completed if t.status == TaskStatus.FAILED),
        }

    def get_completed(self, limit: int = 10) -> list[Task]:
        return self._completed[-limit:]

    def __len__(self) -> int:
        return len(self._queue)
