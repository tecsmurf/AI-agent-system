"""
ReflectionAnalytics — Tracks and analyzes reflection quality over time.

Records every reflection outcome and builds analytics:
  - Quality score trends
  - Retry effectiveness (how often retries improve results)
  - Per-tool reflection scores
  - Comprehensive reasoning metrics
"""

from __future__ import annotations

import json
import logging
import os
from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field

from app.config import COGNITIVE_DIR

logger = logging.getLogger("agent.cognitive.reflection_analytics")

REFLECTION_LOG_FILE = os.path.join(COGNITIVE_DIR, "reflection_log.json")


# ─── Models ─────────────────────────────────────────────────────

class ReflectionEntry(BaseModel):
    """A recorded reflection outcome."""
    query: str = ""
    tool_used: str = ""
    quality_score: float = 0.5
    action: str = "accept"    # accept, retry, refine, switch_tool
    success: bool = True
    was_retry: bool = False
    retry_improved: bool = False
    step_count: int = 1
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ─── Analytics ──────────────────────────────────────────────────

class ReflectionAnalytics:
    """
    Track and analyze reflection quality over time.

    Provides insights into how well the agent's self-evaluation
    works and whether retries actually improve results.
    """

    def __init__(self, log_file: str = REFLECTION_LOG_FILE):
        self._log_file = log_file
        self._entries: list[ReflectionEntry] = []
        self._load_log()

    # ─── Recording ──────────────────────────────────────────

    def record_reflection(
        self,
        query: str,
        tool: str,
        quality_score: float,
        action: str = "accept",
        success: bool = True,
        was_retry: bool = False,
        retry_improved: bool = False,
        step_count: int = 1,
    ) -> None:
        """Record a reflection outcome."""
        entry = ReflectionEntry(
            query=query[:200],
            tool_used=tool,
            quality_score=quality_score,
            action=action,
            success=success,
            was_retry=was_retry,
            retry_improved=retry_improved,
            step_count=step_count,
        )
        self._entries.append(entry)
        self._save_log()
        logger.debug(
            f"Reflection recorded: tool={tool}, quality={quality_score:.2f}, "
            f"action={action}"
        )

    # ─── Quality Trends ─────────────────────────────────────

    def get_reflection_quality_trend(self, last_n: int = 50) -> list[float]:
        """Quality scores over the last N reflections."""
        return [e.quality_score for e in self._entries[-last_n:]]

    def get_avg_quality(self, last_n: int = 50) -> float:
        """Average quality over recent reflections."""
        recent = self._entries[-last_n:]
        if not recent:
            return 0.0
        return round(sum(e.quality_score for e in recent) / len(recent), 3)

    def get_quality_improvement(self) -> float:
        """
        Compare recent quality vs older quality to detect improvement.

        Returns positive value if quality is improving, negative if declining.
        """
        if len(self._entries) < 20:
            return 0.0

        midpoint = len(self._entries) // 2
        older = self._entries[:midpoint]
        newer = self._entries[midpoint:]

        old_avg = sum(e.quality_score for e in older) / len(older)
        new_avg = sum(e.quality_score for e in newer) / len(newer)

        return round(new_avg - old_avg, 3)

    # ─── Retry Analysis ─────────────────────────────────────

    def get_retry_effectiveness(self) -> float:
        """How often retries actually improve the result."""
        retries = [e for e in self._entries if e.was_retry]
        if not retries:
            return 0.0
        improved = sum(1 for e in retries if e.retry_improved)
        return round(improved / len(retries), 3)

    def get_retry_rate(self) -> float:
        """What fraction of reflections trigger retries."""
        if not self._entries:
            return 0.0
        retries = sum(1 for e in self._entries if e.action in ("retry", "refine"))
        return round(retries / len(self._entries), 3)

    # ─── Per-Tool Analysis ──────────────────────────────────

    def get_tool_reflection_scores(self) -> dict[str, float]:
        """Average reflection quality per tool."""
        tool_scores: dict[str, list[float]] = defaultdict(list)
        for e in self._entries:
            tool_scores[e.tool_used].append(e.quality_score)

        return {
            tool: round(sum(scores) / len(scores), 3)
            for tool, scores in tool_scores.items()
        }

    # ─── Comprehensive Analytics ────────────────────────────

    def get_reasoning_analytics(self) -> dict:
        """Comprehensive reasoning metrics."""
        if not self._entries:
            return {
                "total_reflections": 0,
                "avg_quality": 0.0,
                "avg_steps": 0.0,
                "retry_rate": 0.0,
                "retry_effectiveness": 0.0,
                "quality_trend": "insufficient_data",
                "tool_scores": {},
                "action_distribution": {},
            }

        # Action distribution
        action_dist: dict[str, int] = defaultdict(int)
        for e in self._entries:
            action_dist[e.action] += 1

        improvement = self.get_quality_improvement()
        if improvement > 0.05:
            trend = "improving"
        elif improvement < -0.05:
            trend = "declining"
        else:
            trend = "stable"

        return {
            "total_reflections": len(self._entries),
            "avg_quality": self.get_avg_quality(),
            "avg_steps": round(
                sum(e.step_count for e in self._entries) / len(self._entries), 1
            ),
            "retry_rate": self.get_retry_rate(),
            "retry_effectiveness": self.get_retry_effectiveness(),
            "quality_trend": trend,
            "quality_improvement": improvement,
            "tool_scores": self.get_tool_reflection_scores(),
            "action_distribution": dict(action_dist),
            "success_rate": round(
                sum(1 for e in self._entries if e.success) / len(self._entries), 3
            ),
        }

    def get_stats(self) -> dict:
        """Summary statistics for dashboard display."""
        return self.get_reasoning_analytics()

    # ─── Persistence ────────────────────────────────────────

    def _save_log(self) -> None:
        """Persist reflection log to disk."""
        try:
            os.makedirs(os.path.dirname(self._log_file), exist_ok=True)
            data = [e.model_dump(mode="json") for e in self._entries[-500:]]
            with open(self._log_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save reflection log: {e}")

    def _load_log(self) -> None:
        """Load reflection log from disk."""
        if not os.path.exists(self._log_file):
            return
        try:
            with open(self._log_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._entries = [ReflectionEntry(**item) for item in data]
            logger.debug(f"Loaded {len(self._entries)} reflection entries")
        except Exception as e:
            logger.error(f"Failed to load reflection log: {e}")
