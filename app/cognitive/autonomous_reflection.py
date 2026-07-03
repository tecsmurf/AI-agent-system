"""
AutonomousReflector — Periodic self-review of past interactions.

Analyzes recent interactions, failures, and strategies to generate
improvement insights. Can identify weak areas and create actionable
improvement plans using LLM-powered analysis.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Optional

from app.config import COGNITIVE_DIR
from app.provider import chat

logger = logging.getLogger("agent.cognitive.autonomous_reflection")

SELF_REVIEWS_FILE = os.path.join(COGNITIVE_DIR, "self_reviews.json")


class AutonomousReflector:
    """
    Periodic self-review of past interactions, failures, and strategies.

    Runs autonomous reflection cycles to identify weak areas,
    generate improvement insights, and create actionable plans.
    """

    def __init__(
        self,
        failure_analyzer=None,
        strategy_optimizer=None,
        reflection_analytics=None,
        reviews_file: str = SELF_REVIEWS_FILE,
    ):
        self._failure_analyzer = failure_analyzer
        self._strategy_optimizer = strategy_optimizer
        self._reflection_analytics = reflection_analytics
        self._reviews_file = reviews_file
        self._review_history: list[dict] = []
        self._load_reviews()

    # ─── Self-Review ────────────────────────────────────────

    def run_self_review(self, recent_n: int = 20) -> dict:
        """
        Review recent interactions and generate improvement insights.

        Collects data from failure analyzer, strategy optimizer, and
        reflection analytics, then synthesizes into a review summary.
        """
        review = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "scope": f"last_{recent_n}_interactions",
            "findings": [],
            "weak_areas": [],
            "recommendations": [],
        }

        # Collect failure data
        if self._failure_analyzer:
            failure_stats = self._failure_analyzer.get_stats()
            patterns = self._failure_analyzer.get_patterns()

            if failure_stats.get("total_failures", 0) > 0:
                review["findings"].append(
                    f"Total failures: {failure_stats['total_failures']}, "
                    f"recovery rate: {failure_stats['recovery_rate']:.0%}"
                )
                if failure_stats.get("hallucination_rate", 0) > 0.1:
                    review["findings"].append(
                        f"High hallucination rate: {failure_stats['hallucination_rate']:.0%}"
                    )
                    review["weak_areas"].append("hallucination_detection")

                for pattern in patterns[:3]:
                    review["findings"].append(
                        f"Recurring failure: {pattern['error_type']} with "
                        f"{pattern['tool']} ({pattern['occurrences']} times)"
                    )

        # Collect strategy data
        if self._strategy_optimizer:
            strategy_stats = self._strategy_optimizer.get_stats()
            if strategy_stats.get("total_records", 0) > 0:
                review["findings"].append(
                    f"Strategy success rate: {strategy_stats['overall_success_rate']:.0%}"
                )
                if strategy_stats.get("avg_quality", 0) < 0.5:
                    review["weak_areas"].append("overall_quality")

        # Collect reflection data
        if self._reflection_analytics:
            ref_stats = self._reflection_analytics.get_stats()
            if ref_stats.get("total_reflections", 0) > 0:
                review["findings"].append(
                    f"Reflection quality trend: {ref_stats.get('quality_trend', 'unknown')}"
                )
                review["findings"].append(
                    f"Retry effectiveness: {ref_stats.get('retry_effectiveness', 0):.0%}"
                )

                # Identify weak tools
                tool_scores = ref_stats.get("tool_scores", {})
                for tool, score in tool_scores.items():
                    if score < 0.4:
                        review["weak_areas"].append(f"tool:{tool}")

        # Generate recommendations based on findings
        review["recommendations"] = self._generate_recommendations(review)

        # Store review
        self._review_history.append(review)
        self._save_reviews()

        logger.info(
            f"Self-review completed: {len(review['findings'])} findings, "
            f"{len(review['weak_areas'])} weak areas"
        )
        return review

    def identify_weak_areas(self) -> list[str]:
        """
        Identify query types or tools where performance is poor.

        Aggregates weak areas from the most recent reviews.
        """
        weak = set()

        # From failure patterns
        if self._failure_analyzer:
            reliability = self._failure_analyzer.get_tool_reliability()
            for tool, rate in reliability.items():
                if rate < 0.5:
                    weak.add(f"tool:{tool} (low reliability)")

        # From strategy data
        if self._strategy_optimizer:
            matrix = self._strategy_optimizer.get_performance_matrix()
            for qtype, tools in matrix.items():
                for tool, perf in tools.items():
                    if perf.get("success_rate", 1.0) < 0.5 and perf.get("count", 0) >= 3:
                        weak.add(f"{qtype}+{tool} (low success)")

        # From reflection analytics
        if self._reflection_analytics:
            tool_scores = self._reflection_analytics.get_tool_reflection_scores()
            for tool, score in tool_scores.items():
                if score < 0.4:
                    weak.add(f"tool:{tool} (low reflection quality)")

        return sorted(weak)

    def generate_improvement_plan(self) -> str:
        """
        LLM-powered analysis of failures → actionable improvements.

        Uses the LLM to synthesize all cognitive data into a
        human-readable improvement plan.
        """
        # Gather context
        context_parts = ["You are reviewing an AI agent's recent performance.\n"]

        if self._failure_analyzer:
            stats = self._failure_analyzer.get_stats()
            context_parts.append(f"Failure stats: {json.dumps(stats, indent=2)}\n")

        if self._strategy_optimizer:
            stats = self._strategy_optimizer.get_stats()
            context_parts.append(f"Strategy stats: {json.dumps(stats, indent=2)}\n")

        if self._reflection_analytics:
            stats = self._reflection_analytics.get_stats()
            context_parts.append(f"Reflection stats: {json.dumps(stats, indent=2)}\n")

        weak_areas = self.identify_weak_areas()
        if weak_areas:
            context_parts.append(f"Identified weak areas: {', '.join(weak_areas)}\n")

        prompt = "\n".join(context_parts) + (
            "\nBased on this performance data, provide a concise improvement plan "
            "with 3-5 specific, actionable recommendations. Focus on the most "
            "impactful changes. Format as a numbered list."
        )

        try:
            plan = chat(prompt)
            # Store the plan in the latest review
            if self._review_history:
                self._review_history[-1]["improvement_plan"] = plan
                self._save_reviews()
            return plan
        except Exception as e:
            logger.error(f"Failed to generate improvement plan: {e}")
            fallback = "Improvement plan generation failed. Manual review recommended."
            if weak_areas:
                fallback += f"\nIdentified weak areas: {', '.join(weak_areas)}"
            return fallback

    # ─── History ────────────────────────────────────────────

    def get_review_history(self) -> list[dict]:
        """Past self-review summaries."""
        return self._review_history[-20:]

    def get_latest_review(self) -> Optional[dict]:
        """Get the most recent self-review."""
        return self._review_history[-1] if self._review_history else None

    def get_stats(self) -> dict:
        """Review statistics."""
        return {
            "total_reviews": len(self._review_history),
            "weak_areas_current": self.identify_weak_areas(),
            "latest_findings_count": (
                len(self._review_history[-1].get("findings", []))
                if self._review_history else 0
            ),
        }

    # ─── Recommendations ────────────────────────────────────

    def _generate_recommendations(self, review: dict) -> list[str]:
        """Generate simple heuristic recommendations from review data."""
        recs = []

        weak = review.get("weak_areas", [])
        if "hallucination_detection" in weak:
            recs.append("Enable full reflection for all queries to catch hallucinations")
        if "overall_quality" in weak:
            recs.append("Switch to 'thorough' reasoning policy for complex queries")

        for area in weak:
            if area.startswith("tool:"):
                tool = area.split(":", 1)[1]
                recs.append(f"Review and improve tool '{tool}' or reduce its priority")

        if not recs:
            recs.append("Performance is stable — continue monitoring")

        return recs

    # ─── Persistence ────────────────────────────────────────

    def _save_reviews(self) -> None:
        """Persist review history to disk."""
        try:
            os.makedirs(os.path.dirname(self._reviews_file), exist_ok=True)
            with open(self._reviews_file, "w", encoding="utf-8") as f:
                json.dump(self._review_history[-50:], f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save self-reviews: {e}")

    def _load_reviews(self) -> None:
        """Load review history from disk."""
        if not os.path.exists(self._reviews_file):
            return
        try:
            with open(self._reviews_file, "r", encoding="utf-8") as f:
                self._review_history = json.load(f)
            logger.debug(f"Loaded {len(self._review_history)} self-reviews")
        except Exception as e:
            logger.error(f"Failed to load self-reviews: {e}")
