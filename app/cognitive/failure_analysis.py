"""
FailureAnalyzer — Tracks and learns from agent failures.

Records all failure events (hallucinations, empty results, low confidence,
tool failures, validation failures) and identifies recurring patterns to
suggest corrective strategies for similar future queries.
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

logger = logging.getLogger("agent.cognitive.failure_analysis")

FAILURE_LOG_FILE = os.path.join(COGNITIVE_DIR, "failure_log.json")


# ─── Models ─────────────────────────────────────────────────────

class FailureRecord(BaseModel):
    """A structured record of an agent failure."""
    query: str
    tool_used: str
    error_type: str = "unknown"  # hallucination, empty_result, low_confidence, tool_failure, validation_fail
    confidence: float = 0.0
    retry_count: int = 0
    recovery_action: str = "unresolved"  # what fixed it: "switch_tool", "refine_query", "fallback", "unresolved"
    recovered: bool = False
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict = Field(default_factory=dict)


# ─── Analyzer ───────────────────────────────────────────────────

class FailureAnalyzer:
    """
    Tracks agent failures and learns corrective patterns.

    Records every failure event, identifies recurring patterns
    (e.g., "search fails for math queries"), and suggests recovery
    strategies based on what worked in similar past failures.
    """

    def __init__(self, log_file: str = FAILURE_LOG_FILE):
        self._log_file = log_file
        self._failures: list[FailureRecord] = []
        self._load_log()

    # ─── Recording ──────────────────────────────────────────

    def record_failure(self, record: FailureRecord) -> None:
        """Record a failure event."""
        self._failures.append(record)
        self._save_log()
        logger.info(
            f"Failure recorded: type={record.error_type}, tool={record.tool_used}, "
            f"recovered={record.recovered}"
        )

    def record_from_params(
        self,
        query: str,
        tool_used: str,
        error_type: str,
        confidence: float = 0.0,
        retry_count: int = 0,
        recovery_action: str = "unresolved",
        recovered: bool = False,
        **kwargs,
    ) -> FailureRecord:
        """Convenience method to record a failure from parameters."""
        record = FailureRecord(
            query=query,
            tool_used=tool_used,
            error_type=error_type,
            confidence=confidence,
            retry_count=retry_count,
            recovery_action=recovery_action,
            recovered=recovered,
            metadata=kwargs,
        )
        self.record_failure(record)
        return record

    # ─── Pattern Analysis ───────────────────────────────────

    def get_patterns(self) -> list[dict]:
        """
        Identify recurring failure patterns.

        Groups failures by (error_type, tool_used) and returns
        patterns that have occurred more than once.
        """
        pattern_counts: dict[tuple, list[FailureRecord]] = defaultdict(list)
        for f in self._failures:
            key = (f.error_type, f.tool_used)
            pattern_counts[key].append(f)

        patterns = []
        for (error_type, tool), records in pattern_counts.items():
            if len(records) >= 2:
                recovery_actions = [r.recovery_action for r in records if r.recovered]
                patterns.append({
                    "error_type": error_type,
                    "tool": tool,
                    "occurrences": len(records),
                    "recovery_rate": sum(1 for r in records if r.recovered) / len(records),
                    "common_recoveries": list(set(recovery_actions)) if recovery_actions else ["unresolved"],
                    "avg_confidence": round(sum(r.confidence for r in records) / len(records), 3),
                    "sample_queries": [r.query[:60] for r in records[:3]],
                })

        patterns.sort(key=lambda x: x["occurrences"], reverse=True)
        return patterns

    def get_recovery_suggestions(self, query: str, tool: str) -> list[str]:
        """
        Suggest recovery strategies based on similar past failures.

        Looks at failures with the same tool and overlapping keywords,
        and returns recovery actions that worked in those cases.
        """
        suggestions = []
        query_words = set(query.lower().split())

        for f in self._failures:
            if not f.recovered:
                continue

            # Match by tool or by query keyword overlap
            f_words = set(f.query.lower().split())
            overlap = len(query_words & f_words)
            same_tool = f.tool_used == tool

            if same_tool or overlap >= 2:
                if f.recovery_action not in suggestions:
                    suggestions.append(f.recovery_action)

        return suggestions if suggestions else ["try_different_tool", "refine_query"]

    # ─── Statistics ─────────────────────────────────────────

    def get_hallucination_rate(self) -> float:
        """Calculate hallucination rate from failure history."""
        if not self._failures:
            return 0.0
        hallucinations = sum(1 for f in self._failures if f.error_type == "hallucination")
        return round(hallucinations / len(self._failures), 4)

    def get_tool_reliability(self) -> dict[str, float]:
        """
        Calculate reliability (1 - failure_rate) per tool.

        Note: This only reflects failure events, not successes.
        A tool with no failures won't appear here.
        """
        tool_counts: dict[str, int] = defaultdict(int)
        tool_recoveries: dict[str, int] = defaultdict(int)

        for f in self._failures:
            tool_counts[f.tool_used] += 1
            if f.recovered:
                tool_recoveries[f.tool_used] += 1

        result = {}
        for tool, count in tool_counts.items():
            recovery_rate = tool_recoveries.get(tool, 0) / count
            result[tool] = round(recovery_rate, 3)

        return result

    def get_error_distribution(self) -> dict[str, int]:
        """Count failures by error type."""
        dist: dict[str, int] = defaultdict(int)
        for f in self._failures:
            dist[f.error_type] += 1
        return dict(dist)

    def get_recent_failures(self, n: int = 10) -> list[FailureRecord]:
        """Get the N most recent failures."""
        return self._failures[-n:]

    def get_stats(self) -> dict:
        """Summary statistics."""
        if not self._failures:
            return {
                "total_failures": 0,
                "recovery_rate": 0.0,
                "hallucination_rate": 0.0,
                "error_distribution": {},
                "tool_reliability": {},
                "patterns_detected": 0,
            }

        return {
            "total_failures": len(self._failures),
            "recovery_rate": round(
                sum(1 for f in self._failures if f.recovered) / len(self._failures), 3
            ),
            "hallucination_rate": self.get_hallucination_rate(),
            "error_distribution": self.get_error_distribution(),
            "tool_reliability": self.get_tool_reliability(),
            "patterns_detected": len(self.get_patterns()),
            "avg_retry_count": round(
                sum(f.retry_count for f in self._failures) / len(self._failures), 1
            ),
        }

    # ─── Persistence ────────────────────────────────────────

    def _save_log(self) -> None:
        """Persist failure log to disk."""
        try:
            os.makedirs(os.path.dirname(self._log_file), exist_ok=True)
            data = [f.model_dump(mode="json") for f in self._failures[-500:]]
            with open(self._log_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save failure log: {e}")

    def _load_log(self) -> None:
        """Load failure log from disk."""
        if not os.path.exists(self._log_file):
            return
        try:
            with open(self._log_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._failures = [FailureRecord(**item) for item in data]
            logger.debug(f"Loaded {len(self._failures)} failure records")
        except Exception as e:
            logger.error(f"Failed to load failure log: {e}")
