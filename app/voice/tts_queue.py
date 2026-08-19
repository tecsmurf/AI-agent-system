"""
TTSQueue — Async text-to-speech job queue with cancellation.

Manages a queue of text-to-speech jobs with priority, cancellation,
and drain support. Integrates with VoiceSpeaker for actual speech
output while providing control for barge-in/interruption handling.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional

logger = logging.getLogger("agent.voice.tts_queue")


class TTSPriority(Enum):
    """Priority levels for TTS jobs."""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    URGENT = 3       # Interrupts current speech


class TTSJobStatus(Enum):
    """Status of a TTS job."""
    QUEUED = "queued"
    SPEAKING = "speaking"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class TTSJob:
    """A text-to-speech job in the queue."""
    text: str
    priority: TTSPriority = TTSPriority.NORMAL
    job_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    status: TTSJobStatus = TTSJobStatus.QUEUED
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    source: str = "agent"              # Who created this job
    interruptible: bool = True         # Can be interrupted by barge-in
    on_complete: Optional[Callable] = None   # Callback when done
    on_cancel: Optional[Callable] = None     # Callback when cancelled

    def __lt__(self, other):
        """Priority queue comparison (higher priority = processed first)."""
        if not isinstance(other, TTSJob):
            return NotImplemented
        # Higher priority value = higher priority
        # If same priority, earlier created = higher priority
        if self.priority.value != other.priority.value:
            return self.priority.value > other.priority.value
        return self.created_at < other.created_at


class TTSQueue:
    """
    Manages a queue of TTS jobs with priority and cancellation.

    Features:
        - Priority-based ordering (URGENT > HIGH > NORMAL > LOW)
        - Job cancellation (individual or all)
        - Barge-in support (cancel current + drain queue)
        - Job lifecycle callbacks
        - Queue size limits
        - Statistics tracking

    Usage:
        tts_queue = TTSQueue(speak_fn=speaker.speak_sync)
        tts_queue.start()

        tts_queue.enqueue("Hello, how can I help?")
        tts_queue.enqueue("System alert!", priority=TTSPriority.URGENT)

        # Barge-in
        tts_queue.cancel_all()
    """

    def __init__(
        self,
        speak_fn: Optional[Callable[[str], None]] = None,
        max_queue_size: int = 50,
        max_text_length: int = 5000,
    ):
        self._speak_fn = speak_fn
        self._max_queue_size = max_queue_size
        self._max_text_length = max_text_length

        self._queue: queue.PriorityQueue[TTSJob] = queue.PriorityQueue()
        self._current_job: Optional[TTSJob] = None
        self._thread: Optional[threading.Thread] = None
        self._is_running = False
        self._cancel_current = threading.Event()
        self._lock = threading.Lock()

        # Stats
        self._total_enqueued: int = 0
        self._total_completed: int = 0
        self._total_cancelled: int = 0
        self._total_failed: int = 0

        # History (last N jobs)
        self._history: list[TTSJob] = []
        self._history_size = 100

    def start(self):
        """Start the TTS queue processing thread."""
        if self._is_running:
            return

        self._is_running = True
        self._thread = threading.Thread(target=self._process_loop, daemon=True)
        self._thread.start()
        logger.info("TTS queue started")

    def stop(self):
        """Stop the TTS queue and cancel all pending jobs."""
        self._is_running = False
        self.cancel_all()
        # Enqueue sentinel to unblock
        sentinel = TTSJob(text="", priority=TTSPriority.URGENT)
        sentinel.status = TTSJobStatus.CANCELLED
        self._queue.put(sentinel)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        logger.info("TTS queue stopped")

    def enqueue(
        self,
        text: str,
        priority: TTSPriority = TTSPriority.NORMAL,
        source: str = "agent",
        interruptible: bool = True,
        on_complete: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
    ) -> Optional[TTSJob]:
        """
        Add a TTS job to the queue.

        Args:
            text: Text to speak.
            priority: Job priority level.
            source: Who created this job.
            interruptible: Whether this job can be interrupted.
            on_complete: Callback when job completes.
            on_cancel: Callback when job is cancelled.

        Returns:
            The created TTSJob, or None if queue is full.
        """
        if not text or not text.strip():
            return None

        # Truncate very long text
        if len(text) > self._max_text_length:
            text = text[:self._max_text_length] + "..."
            logger.warning(f"TTS text truncated to {self._max_text_length} chars")

        # Check queue capacity
        if self._queue.qsize() >= self._max_queue_size:
            logger.warning("TTS queue full, dropping job")
            return None

        job = TTSJob(
            text=text.strip(),
            priority=priority,
            source=source,
            interruptible=interruptible,
            on_complete=on_complete,
            on_cancel=on_cancel,
        )

        # Urgent jobs cancel current speech
        if priority == TTSPriority.URGENT:
            self.cancel_current()

        self._queue.put(job)
        self._total_enqueued += 1

        logger.debug(
            f"TTS job enqueued: [{job.job_id}] "
            f"priority={priority.name}, "
            f"text='{text[:40]}...'"
        )

        return job

    def cancel_current(self):
        """Cancel the currently speaking job."""
        self._cancel_current.set()
        with self._lock:
            if self._current_job and self._current_job.interruptible:
                self._current_job.status = TTSJobStatus.CANCELLED
                self._current_job.completed_at = time.time()
                self._total_cancelled += 1
                if self._current_job.on_cancel:
                    try:
                        self._current_job.on_cancel()
                    except Exception:
                        pass
                logger.debug(f"Cancelled current TTS job: [{self._current_job.job_id}]")

    def cancel_all(self):
        """Cancel current speech and drain the entire queue."""
        self.cancel_current()

        cancelled = 0
        while not self._queue.empty():
            try:
                job = self._queue.get_nowait()
                job.status = TTSJobStatus.CANCELLED
                job.completed_at = time.time()
                cancelled += 1
                self._total_cancelled += 1
                if job.on_cancel:
                    try:
                        job.on_cancel()
                    except Exception:
                        pass
            except queue.Empty:
                break

        if cancelled > 0:
            logger.info(f"Cancelled {cancelled} queued TTS jobs")

    def cancel_job(self, job_id: str) -> bool:
        """Cancel a specific queued job by ID."""
        # Note: PriorityQueue doesn't support removal by ID efficiently
        # Mark it for skipping during processing
        # This is a best-effort implementation
        return False  # TODO: implement with job registry

    def _process_loop(self):
        """Background loop that processes TTS jobs."""
        while self._is_running:
            try:
                job = self._queue.get(timeout=1.0)

                if job.status == TTSJobStatus.CANCELLED:
                    continue

                if not job.text:
                    continue

                # Start speaking
                self._cancel_current.clear()
                with self._lock:
                    self._current_job = job
                    job.status = TTSJobStatus.SPEAKING
                    job.started_at = time.time()

                try:
                    if self._speak_fn and not self._cancel_current.is_set():
                        self._speak_fn(job.text)

                    if self._cancel_current.is_set():
                        job.status = TTSJobStatus.CANCELLED
                        self._total_cancelled += 1
                    else:
                        job.status = TTSJobStatus.COMPLETED
                        self._total_completed += 1
                        if job.on_complete:
                            try:
                                job.on_complete()
                            except Exception:
                                pass

                except Exception as e:
                    job.status = TTSJobStatus.FAILED
                    self._total_failed += 1
                    logger.error(f"TTS job [{job.job_id}] failed: {e}")

                finally:
                    job.completed_at = time.time()
                    with self._lock:
                        self._current_job = None
                    self._add_to_history(job)

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"TTS queue error: {e}")

    def _add_to_history(self, job: TTSJob):
        """Add a completed/cancelled/failed job to history."""
        self._history.append(job)
        if len(self._history) > self._history_size:
            self._history = self._history[-self._history_size:]

    @property
    def is_speaking(self) -> bool:
        with self._lock:
            return self._current_job is not None and \
                   self._current_job.status == TTSJobStatus.SPEAKING

    @property
    def queue_size(self) -> int:
        return self._queue.qsize()

    @property
    def is_empty(self) -> bool:
        return self._queue.empty() and not self.is_speaking

    @property
    def current_job(self) -> Optional[TTSJob]:
        return self._current_job

    def get_status(self) -> dict:
        """Return queue status."""
        return {
            "is_running": self._is_running,
            "is_speaking": self.is_speaking,
            "queue_size": self.queue_size,
            "total_enqueued": self._total_enqueued,
            "total_completed": self._total_completed,
            "total_cancelled": self._total_cancelled,
            "total_failed": self._total_failed,
            "current_job": (
                self._current_job.job_id if self._current_job else None
            ),
        }

    def get_history(self, limit: int = 20) -> list[dict]:
        """Return recent job history."""
        return [
            {
                "job_id": j.job_id,
                "text": j.text[:50],
                "status": j.status.value,
                "priority": j.priority.name,
                "source": j.source,
                "duration": (
                    round(j.completed_at - j.started_at, 2)
                    if j.started_at and j.completed_at else None
                ),
            }
            for j in self._history[-limit:]
        ]
