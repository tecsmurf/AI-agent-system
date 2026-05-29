"""
AgentLogger — Structured logging and execution tracing.

Provides file-based logging with JSON-structured entries,
execution tracing per session, and latency tracking.
"""

from __future__ import annotations

import logging
import json
import os
from datetime import datetime, timezone

from app.config import LOG_FILE, LOG_FORMAT, LOG_LEVEL, LOG_DIR


def setup_logging() -> None:
    """
    Configure the logging system for the entire agent framework.

    Creates both file and console handlers with appropriate formatting.
    Call this once at application startup.
    """
    os.makedirs(LOG_DIR, exist_ok=True)

    # Root logger for the agent namespace
    root_logger = logging.getLogger("agent")
    root_logger.setLevel(getattr(logging, LOG_LEVEL, logging.DEBUG))

    # Avoid duplicate handlers on re-init
    if root_logger.handlers:
        return

    # File handler — detailed logs
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))

    # Console handler — warnings and errors only (Rich handles normal output)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    root_logger.info("Logging system initialized")


class ExecutionTracer:
    """
    Traces the full execution flow of a single query for debugging.

    Records each step the agent takes so the full reasoning chain
    can be inspected after execution.
    """

    def __init__(self, session_id: str, query: str):
        self.session_id = session_id
        self.query = query
        self.steps: list[dict] = []
        self.start_time = datetime.now(timezone.utc)
        self._logger = logging.getLogger("agent.trace")

    def add_step(self, action: str, detail: str, **metadata) -> None:
        """Record a step in the execution trace."""
        step = {
            "step": len(self.steps) + 1,
            "action": action,
            "detail": detail[:500],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **metadata,
        }
        self.steps.append(step)
        self._logger.debug(f"[{self.session_id}] Step {step['step']}: {action} — {detail[:100]}")

    def get_trace(self) -> dict:
        """Get the complete execution trace."""
        return {
            "session_id": self.session_id,
            "query": self.query,
            "started": self.start_time.isoformat(),
            "total_steps": len(self.steps),
            "steps": self.steps,
        }

    def save_trace(self) -> None:
        """Persist the trace to a JSON file."""
        trace_dir = os.path.join(LOG_DIR, "traces")
        os.makedirs(trace_dir, exist_ok=True)

        filename = f"trace_{self.session_id}_{self.start_time.strftime('%Y%m%d_%H%M%S')}.json"
        filepath = os.path.join(trace_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.get_trace(), f, indent=2, default=str)

        self._logger.info(f"Trace saved: {filepath}")
