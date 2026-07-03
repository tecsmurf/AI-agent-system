"""
StrategyOptimizer — Learns optimal strategies from experience.

Tracks which tools, personas, and reasoning policies produce the
best results for different query types. Over time, the optimizer
builds a performance matrix and can recommend the best strategy
for new queries based on historical data.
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

logger = logging.getLogger("agent.cognitive.strategy_optimizer")

STRATEGY_LOG_FILE = os.path.join(COGNITIVE_DIR, "strategy_log.json")

# ─── Query Type Classification ──────────────────────────────────

QUERY_TYPE_KEYWORDS = {
    "factual": ["what is", "who is", "define", "explain", "tell me about", "describe", "meaning of"],
    "code": ["code", "function", "implement", "debug", "python", "javascript", "program", "script", "class", "algorithm"],
    "analysis": ["analyze", "compare", "pros and cons", "evaluate", "assess", "review", "critique", "trade-off"],
    "math": ["calculate", "compute", "solve", "equation", "math", "formula", "percentage", "sum", "average"],
    "creative": ["write", "create", "generate", "story", "poem", "design", "brainstorm", "suggest", "idea"],
    "research": ["research", "study", "investigate", "explore", "find out", "discover", "survey", "literature"],
}


# ─── Models ─────────────────────────────────────────────────────

class StrategyRecord(BaseModel):
    """Record of a strategy outcome."""
    query: str = ""
    query_type: str = "unknown"
    tool_used: str = ""
    persona: str = "default"
    policy: str = "balanced"
    confidence: float = 0.0
    quality_score: float = 0.0
    success: bool = True
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ─── Optimizer ──────────────────────────────────────────────────

class StrategyOptimizer:
    """
    Learns optimal strategies for different query types.

    Tracks outcomes across tool×persona×policy combinations and
    builds performance matrices to recommend the best approach.
    """

    def __init__(self, log_file: str = STRATEGY_LOG_FILE):
        self._log_file = log_file
        self._records: list[StrategyRecord] = []
        self._load_log()

    # ─── Recording ──────────────────────────────────────────

    def record_outcome(self, record: StrategyRecord) -> None:
        """Record the outcome of a strategy."""
        self._records.append(record)
        self._save_log()
        logger.debug(
            f"Strategy recorded: type={record.query_type}, tool={record.tool_used}, "
            f"success={record.success}, quality={record.quality_score:.2f}"
        )

    def record_from_params(
        self,
        query: str,
        tool_used: str,
        confidence: float,
        quality_score: float = 0.0,
        success: bool = True,
        persona: str = "default",
        policy: str = "balanced",
    ) -> StrategyRecord:
        """Convenience method to record a strategy from parameters."""
        query_type = self.classify_query_type(query)
        record = StrategyRecord(
            query=query[:200],
            query_type=query_type,
            tool_used=tool_used,
            persona=persona,
            policy=policy,
            confidence=confidence,
            quality_score=quality_score,
            success=success,
        )
        self.record_outcome(record)
        return record

    # ─── Classification ─────────────────────────────────────

    def classify_query_type(self, query: str) -> str:
        """
        Classify a query into a type category using keyword matching.

        Uses heuristic keyword matching (no LLM call) for zero-cost
        classification.
        """
        q = query.lower()
        scores: dict[str, int] = defaultdict(int)

        for qtype, keywords in QUERY_TYPE_KEYWORDS.items():
            for kw in keywords:
                if kw in q:
                    scores[qtype] += 1

        if not scores:
            return "general"

        return max(scores, key=scores.get)

    # ─── Recommendations ────────────────────────────────────

    def recommend_tool(self, query: str) -> Optional[tuple[str, float]]:
        """
        Recommend best tool for a query type based on past performance.

        Returns:
            Tuple of (tool_name, expected_quality_score) or None if no data.
        """
        query_type = self.classify_query_type(query)
        type_records = [r for r in self._records if r.query_type == query_type and r.success]

        if not type_records:
            return None

        # Average quality per tool
        tool_quality: dict[str, list[float]] = defaultdict(list)
        for r in type_records:
            tool_quality[r.tool_used].append(r.quality_score)

        best_tool = max(
            tool_quality,
            key=lambda t: sum(tool_quality[t]) / len(tool_quality[t]),
        )
        avg_quality = sum(tool_quality[best_tool]) / len(tool_quality[best_tool])
        return (best_tool, round(avg_quality, 3))

    def recommend_persona(self, query: str) -> Optional[str]:
        """Recommend best persona for a query type."""
        query_type = self.classify_query_type(query)
        type_records = [r for r in self._records if r.query_type == query_type and r.success]

        if not type_records:
            return None

        persona_quality: dict[str, list[float]] = defaultdict(list)
        for r in type_records:
            persona_quality[r.persona].append(r.quality_score)

        return max(
            persona_quality,
            key=lambda p: sum(persona_quality[p]) / len(persona_quality[p]),
        )

    def recommend_policy(self, query: str) -> Optional[str]:
        """Recommend best reasoning policy for a query type."""
        query_type = self.classify_query_type(query)
        type_records = [r for r in self._records if r.query_type == query_type and r.success]

        if not type_records:
            return None

        policy_quality: dict[str, list[float]] = defaultdict(list)
        for r in type_records:
            policy_quality[r.policy].append(r.quality_score)

        return max(
            policy_quality,
            key=lambda p: sum(policy_quality[p]) / len(policy_quality[p]),
        )

    # ─── Analytics ──────────────────────────────────────────

    def get_performance_matrix(self) -> dict[str, dict[str, dict]]:
        """
        Build a Tool × QueryType performance matrix.

        Returns:
            Nested dict: {query_type: {tool: {avg_quality, success_rate, count}}}
        """
        matrix: dict[str, dict[str, dict]] = defaultdict(lambda: defaultdict(dict))

        # Group by (query_type, tool)
        groups: dict[tuple, list[StrategyRecord]] = defaultdict(list)
        for r in self._records:
            groups[(r.query_type, r.tool_used)].append(r)

        for (qtype, tool), records in groups.items():
            matrix[qtype][tool] = {
                "avg_quality": round(
                    sum(r.quality_score for r in records) / len(records), 3
                ),
                "success_rate": round(
                    sum(1 for r in records if r.success) / len(records), 3
                ),
                "avg_confidence": round(
                    sum(r.confidence for r in records) / len(records), 3
                ),
                "count": len(records),
            }

        return dict(matrix)

    def get_query_type_distribution(self) -> dict[str, int]:
        """Count records by query type."""
        dist: dict[str, int] = defaultdict(int)
        for r in self._records:
            dist[r.query_type] += 1
        return dict(dist)

    def get_stats(self) -> dict:
        """Summary statistics."""
        if not self._records:
            return {
                "total_records": 0,
                "query_types_seen": 0,
                "tools_used": 0,
                "overall_success_rate": 0.0,
            }

        return {
            "total_records": len(self._records),
            "query_types_seen": len(set(r.query_type for r in self._records)),
            "tools_used": len(set(r.tool_used for r in self._records)),
            "overall_success_rate": round(
                sum(1 for r in self._records if r.success) / len(self._records), 3
            ),
            "avg_quality": round(
                sum(r.quality_score for r in self._records) / len(self._records), 3
            ),
            "query_type_distribution": self.get_query_type_distribution(),
        }

    # ─── Persistence ────────────────────────────────────────

    def _save_log(self) -> None:
        """Persist strategy log to disk."""
        try:
            os.makedirs(os.path.dirname(self._log_file), exist_ok=True)
            data = [r.model_dump(mode="json") for r in self._records[-1000:]]
            with open(self._log_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save strategy log: {e}")

    def _load_log(self) -> None:
        """Load strategy log from disk."""
        if not os.path.exists(self._log_file):
            return
        try:
            with open(self._log_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._records = [StrategyRecord(**item) for item in data]
            logger.debug(f"Loaded {len(self._records)} strategy records")
        except Exception as e:
            logger.error(f"Failed to load strategy log: {e}")
