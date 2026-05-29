"""
BenchmarkRunner — Evaluation framework for the agent system.

Runs predefined test cases and measures:
  - Tool selection accuracy
  - Response quality
  - Latency
  - Reasoning depth
"""

from __future__ import annotations

import time
import json
import os
import logging
from datetime import datetime, timezone
from pydantic import BaseModel, Field

logger = logging.getLogger("agent.benchmark")


class BenchmarkCase(BaseModel):
    query: str
    expected_tool: str = ""
    expected_keywords: list[str] = Field(default_factory=list)
    category: str = "general"


class BenchmarkResult(BaseModel):
    query: str
    expected_tool: str
    actual_tool: str
    tool_correct: bool
    response_preview: str
    keyword_hits: int = 0
    keyword_total: int = 0
    latency_ms: float = 0.0
    confidence: float = 0.0


# Built-in test cases
DEFAULT_CASES = [
    BenchmarkCase(query="What is machine learning?", expected_tool="search", expected_keywords=["machine", "learning", "algorithm"], category="factual"),
    BenchmarkCase(query="Calculate 15 * 8 + 20", expected_tool="calculate", expected_keywords=["140"], category="math"),
    BenchmarkCase(query="Why is Python popular?", expected_tool="answer", expected_keywords=["python"], category="opinion"),
    BenchmarkCase(query="Summarize the concept of neural networks", expected_tool="search", expected_keywords=["neural", "network"], category="factual"),
]


class BenchmarkRunner:
    """Runs benchmark test cases against the agent."""

    def __init__(self, cases: list[BenchmarkCase] | None = None):
        self.cases = cases or DEFAULT_CASES
        self.results: list[BenchmarkResult] = []

    def run(self, agent_fn) -> list[BenchmarkResult]:
        """Run all benchmark cases. agent_fn should accept a query and return a result dict."""
        self.results = []
        for case in self.cases:
            start = time.perf_counter()
            try:
                result = agent_fn(case.query)
                latency = (time.perf_counter() - start) * 1000

                actual_tool = result.get("tool_used", "unknown")
                response = result.get("response", "")
                confidence = result.get("confidence", 0.0)

                keyword_hits = sum(1 for kw in case.expected_keywords if kw.lower() in response.lower())

                self.results.append(BenchmarkResult(
                    query=case.query,
                    expected_tool=case.expected_tool,
                    actual_tool=actual_tool,
                    tool_correct=(actual_tool == case.expected_tool),
                    response_preview=response[:100],
                    keyword_hits=keyword_hits,
                    keyword_total=len(case.expected_keywords),
                    latency_ms=round(latency, 1),
                    confidence=confidence,
                ))
            except Exception as e:
                logger.error(f"Benchmark case failed: {case.query} — {e}")
                self.results.append(BenchmarkResult(
                    query=case.query, expected_tool=case.expected_tool,
                    actual_tool="error", tool_correct=False,
                    response_preview=str(e)[:100],
                ))
        return self.results

    def get_summary(self) -> dict:
        if not self.results:
            return {"error": "No results"}
        total = len(self.results)
        correct = sum(1 for r in self.results if r.tool_correct)
        avg_latency = sum(r.latency_ms for r in self.results) / total
        avg_conf = sum(r.confidence for r in self.results) / total
        return {
            "total_cases": total,
            "tool_accuracy": f"{correct/total:.0%}",
            "avg_latency_ms": round(avg_latency, 1),
            "avg_confidence": round(avg_conf, 2),
        }

    def save_results(self, filepath: str = "data/benchmarks/results.json") -> None:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "summary": self.get_summary(),
            "results": [r.model_dump() for r in self.results],
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)
        logger.info(f"Benchmark results saved to {filepath}")
