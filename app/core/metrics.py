"""
MetricsCollector — Cost, token, and latency tracking.

Tracks performance metrics across all agent operations:
  - Token usage per model
  - Inference latency
  - Tool execution timing
  - Memory usage
"""

from __future__ import annotations

import time
import logging
from collections import defaultdict
from datetime import datetime, timezone

from pydantic import BaseModel, Field

logger = logging.getLogger("agent.metrics")


class MetricEntry(BaseModel):
    """A single metric data point."""
    name: str
    value: float
    unit: str = ""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    tags: dict[str, str] = Field(default_factory=dict)


class MetricsCollector:
    """
    Collects and aggregates performance metrics.

    Tracks:
      - Token usage per model/provider
      - Inference latency
      - Tool execution times
      - Query throughput
      - Memory operations
    """

    def __init__(self):
        self._metrics: list[MetricEntry] = []
        self._counters: dict[str, float] = defaultdict(float)
        self._timers: dict[str, list[float]] = defaultdict(list)

    # ─── Recording ──────────────────────────────────────────

    def record(self, name: str, value: float, unit: str = "", **tags) -> None:
        """Record a metric value."""
        entry = MetricEntry(name=name, value=value, unit=unit, tags=tags)
        self._metrics.append(entry)
        logger.debug(f"Metric: {name}={value}{unit} tags={tags}")

    def increment(self, name: str, amount: float = 1.0) -> None:
        """Increment a counter."""
        self._counters[name] += amount

    def record_tokens(self, tokens: int, model: str, provider: str) -> None:
        """Record token usage."""
        self.record("tokens_used", tokens, "tokens", model=model, provider=provider)
        self.increment("total_tokens", tokens)
        self.increment(f"tokens_{provider}", tokens)

    def record_latency(self, component: str, latency_ms: float) -> None:
        """Record latency for a component."""
        self.record("latency", latency_ms, "ms", component=component)
        self._timers[component].append(latency_ms)

    def record_tool_execution(self, tool: str, latency_ms: float, success: bool) -> None:
        """Record a tool execution."""
        self.record("tool_execution", latency_ms, "ms", tool=tool, success=str(success))
        self.increment("total_tool_executions")
        if not success:
            self.increment("tool_failures")

    def record_query(self) -> None:
        """Record a query processed."""
        self.increment("total_queries")

    # ─── Aggregation ────────────────────────────────────────

    def get_summary(self) -> dict:
        """Get a summary of all collected metrics."""
        return {
            "total_queries": int(self._counters.get("total_queries", 0)),
            "total_tokens": int(self._counters.get("total_tokens", 0)),
            "total_tool_executions": int(self._counters.get("total_tool_executions", 0)),
            "tool_failures": int(self._counters.get("tool_failures", 0)),
            "avg_latency": self._avg_latency(),
            "latency_by_component": self._latency_by_component(),
            "counters": dict(self._counters),
        }

    def _avg_latency(self) -> dict[str, float]:
        """Average latency per component."""
        result = {}
        for component, times in self._timers.items():
            if times:
                result[component] = round(sum(times) / len(times), 1)
        return result

    def _latency_by_component(self) -> dict[str, dict]:
        """Detailed latency stats per component."""
        result = {}
        for component, times in self._timers.items():
            if times:
                result[component] = {
                    "avg_ms": round(sum(times) / len(times), 1),
                    "min_ms": round(min(times), 1),
                    "max_ms": round(max(times), 1),
                    "count": len(times),
                }
        return result

    def get_token_breakdown(self) -> dict[str, int]:
        """Token usage breakdown by provider."""
        return {
            k.replace("tokens_", ""): int(v)
            for k, v in self._counters.items()
            if k.startswith("tokens_") and k != "total_tokens"
        }

    def reset(self) -> None:
        """Reset all metrics."""
        self._metrics.clear()
        self._counters.clear()
        self._timers.clear()

    def __repr__(self) -> str:
        return f"MetricsCollector(queries={int(self._counters.get('total_queries', 0))}, tokens={int(self._counters.get('total_tokens', 0))})"
