"""
MetaLearningAgent — Supervisor for all cognitive optimization subsystems.

The meta-agent orchestrates:
  - Memory evolution (decay, reinforcement, anchoring)
  - Failure analysis (pattern detection, recovery strategies)
  - Strategy optimization (tool/persona/policy learning)
  - Knowledge graph (concept relationships)
  - Reflection analytics (quality trends)
  - Autonomous reflection (self-review, improvement plans)

Runs optimization cycles, generates cognitive health reports,
and suggests runtime policy refinements.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from app.cognitive.memory_evolution import MemoryEvolution
from app.cognitive.failure_analysis import FailureAnalyzer
from app.cognitive.strategy_optimizer import StrategyOptimizer
from app.cognitive.knowledge_graph import KnowledgeGraph
from app.cognitive.reflection_analytics import ReflectionAnalytics
from app.cognitive.autonomous_reflection import AutonomousReflector

logger = logging.getLogger("agent.cognitive.meta_agent")


class MetaLearningAgent:
    """
    Supervisor agent that coordinates all cognitive optimization.

    Runs optimization cycles that exercise every cognitive subsystem
    and produces health dashboards and optimization reports.
    """

    def __init__(
        self,
        memory_evolution: MemoryEvolution,
        failure_analyzer: FailureAnalyzer,
        strategy_optimizer: StrategyOptimizer,
        knowledge_graph: KnowledgeGraph,
        reflection_analytics: ReflectionAnalytics,
        autonomous_reflector: AutonomousReflector,
    ):
        self.memory_evolution = memory_evolution
        self.failure_analyzer = failure_analyzer
        self.strategy_optimizer = strategy_optimizer
        self.knowledge_graph = knowledge_graph
        self.reflection_analytics = reflection_analytics
        self.autonomous_reflector = autonomous_reflector
        self._cycle_count = 0
        self._last_cycle: Optional[datetime] = None
        self._cycle_history: list[dict] = []

    # ─── Optimization Cycle ─────────────────────────────────

    def run_optimization_cycle(self, memories: list[dict] = None) -> dict:
        """
        Run a full cognitive optimization cycle.

        Steps:
        1. Decay old memories
        2. Analyze failure patterns
        3. Update strategy recommendations
        4. Run autonomous reflection
        5. Generate optimization report
        """
        self._cycle_count += 1
        self._last_cycle = datetime.now(timezone.utc)
        results = {
            "cycle": self._cycle_count,
            "timestamp": self._last_cycle.isoformat(),
            "steps": {},
        }

        # Step 1: Memory evolution
        try:
            if memories:
                evo_result = self.memory_evolution.run_evolution_cycle(memories)
            else:
                evo_result = self.memory_evolution.get_stats()
            results["steps"]["memory_evolution"] = evo_result
        except Exception as e:
            results["steps"]["memory_evolution"] = {"error": str(e)}
            logger.error(f"Memory evolution failed: {e}")

        # Step 2: Failure analysis
        try:
            failure_stats = self.failure_analyzer.get_stats()
            patterns = self.failure_analyzer.get_patterns()
            results["steps"]["failure_analysis"] = {
                "stats": failure_stats,
                "patterns_detected": len(patterns),
                "top_patterns": patterns[:3],
            }
        except Exception as e:
            results["steps"]["failure_analysis"] = {"error": str(e)}
            logger.error(f"Failure analysis failed: {e}")

        # Step 3: Strategy update
        try:
            strategy_stats = self.strategy_optimizer.get_stats()
            results["steps"]["strategy_optimization"] = strategy_stats
        except Exception as e:
            results["steps"]["strategy_optimization"] = {"error": str(e)}
            logger.error(f"Strategy optimization failed: {e}")

        # Step 4: Knowledge graph stats
        try:
            graph_stats = self.knowledge_graph.get_stats()
            results["steps"]["knowledge_graph"] = graph_stats
        except Exception as e:
            results["steps"]["knowledge_graph"] = {"error": str(e)}
            logger.error(f"Knowledge graph stats failed: {e}")

        # Step 5: Reflection analytics
        try:
            ref_stats = self.reflection_analytics.get_stats()
            results["steps"]["reflection_analytics"] = ref_stats
        except Exception as e:
            results["steps"]["reflection_analytics"] = {"error": str(e)}
            logger.error(f"Reflection analytics failed: {e}")

        # Step 6: Autonomous reflection (self-review)
        try:
            review = self.autonomous_reflector.run_self_review()
            results["steps"]["autonomous_reflection"] = {
                "findings": len(review.get("findings", [])),
                "weak_areas": review.get("weak_areas", []),
                "recommendations": review.get("recommendations", []),
            }
        except Exception as e:
            results["steps"]["autonomous_reflection"] = {"error": str(e)}
            logger.error(f"Autonomous reflection failed: {e}")

        self._cycle_history.append(results)
        logger.info(f"Optimization cycle #{self._cycle_count} completed")
        return results

    # ─── Cognitive Health ───────────────────────────────────

    def get_cognitive_health(self) -> dict:
        """
        System-wide cognitive health dashboard data.

        Aggregates key metrics from all subsystems into a single
        health overview.
        """
        health = {
            "overall_status": "healthy",
            "optimization_cycles": self._cycle_count,
            "last_cycle": self._last_cycle.isoformat() if self._last_cycle else None,
            "subsystems": {},
        }

        # Memory evolution health
        evo_stats = self.memory_evolution.get_stats()
        health["subsystems"]["memory_evolution"] = {
            "status": "active" if evo_stats["total_cycles"] > 0 else "idle",
            "tracked_documents": evo_stats["tracked_documents"],
            "anchored": evo_stats["anchored_count"],
        }

        # Failure health
        fail_stats = self.failure_analyzer.get_stats()
        failure_status = "healthy"
        if fail_stats.get("total_failures", 0) > 0:
            recovery = fail_stats.get("recovery_rate", 0)
            if recovery < 0.3:
                failure_status = "critical"
            elif recovery < 0.6:
                failure_status = "warning"
        health["subsystems"]["failure_analysis"] = {
            "status": failure_status,
            "total_failures": fail_stats.get("total_failures", 0),
            "recovery_rate": fail_stats.get("recovery_rate", 0),
            "hallucination_rate": fail_stats.get("hallucination_rate", 0),
        }

        # Strategy health
        strat_stats = self.strategy_optimizer.get_stats()
        health["subsystems"]["strategy_optimizer"] = {
            "status": "learning" if strat_stats.get("total_records", 0) > 0 else "idle",
            "records": strat_stats.get("total_records", 0),
            "success_rate": strat_stats.get("overall_success_rate", 0),
        }

        # Knowledge graph health
        graph_stats = self.knowledge_graph.get_stats()
        health["subsystems"]["knowledge_graph"] = {
            "status": "active" if graph_stats["total_concepts"] > 0 else "empty",
            "concepts": graph_stats["total_concepts"],
            "relationships": graph_stats["total_relationships"],
        }

        # Reflection health
        ref_stats = self.reflection_analytics.get_stats()
        ref_status = "healthy"
        if ref_stats.get("total_reflections", 0) > 10:
            quality = ref_stats.get("avg_quality", 0)
            if quality < 0.3:
                ref_status = "critical"
            elif quality < 0.5:
                ref_status = "warning"
        health["subsystems"]["reflection_analytics"] = {
            "status": ref_status,
            "total_reflections": ref_stats.get("total_reflections", 0),
            "avg_quality": ref_stats.get("avg_quality", 0),
            "trend": ref_stats.get("quality_trend", "unknown"),
        }

        # Compute overall status
        statuses = [s.get("status", "healthy") for s in health["subsystems"].values()]
        if "critical" in statuses:
            health["overall_status"] = "critical"
        elif "warning" in statuses:
            health["overall_status"] = "warning"

        return health

    # ─── Policy Suggestions ─────────────────────────────────

    def suggest_policy_refinement(self) -> dict:
        """
        Suggest changes to reasoning policies based on performance.

        Analyzes strategy and reflection data to recommend
        parameter adjustments.
        """
        suggestions = {
            "changes": [],
            "reasoning": [],
        }

        # Analyze retry effectiveness
        ref_stats = self.reflection_analytics.get_stats()
        retry_eff = ref_stats.get("retry_effectiveness", 0)
        retry_rate = ref_stats.get("retry_rate", 0)

        if retry_rate > 0.3 and retry_eff < 0.3:
            suggestions["changes"].append({
                "parameter": "max_retries",
                "current": "2",
                "suggested": "1",
                "reason": "High retry rate but low effectiveness — retries aren't helping",
            })
            suggestions["reasoning"].append(
                "Retries are triggered frequently but rarely improve results. "
                "Consider reducing max_retries or increasing the execute_threshold."
            )

        if retry_rate < 0.05 and ref_stats.get("avg_quality", 1) < 0.5:
            suggestions["changes"].append({
                "parameter": "enable_reflection",
                "current": "auto",
                "suggested": "full",
                "reason": "Low quality but almost no retries — needs more self-correction",
            })
            suggestions["reasoning"].append(
                "Results have low quality scores but reflection rarely triggers retries. "
                "Switch to full reflection depth."
            )

        # Analyze failure patterns
        fail_stats = self.failure_analyzer.get_stats()
        if fail_stats.get("hallucination_rate", 0) > 0.15:
            suggestions["changes"].append({
                "parameter": "min_confidence",
                "current": "0.3",
                "suggested": "0.5",
                "reason": "High hallucination rate — raise minimum confidence threshold",
            })
            suggestions["reasoning"].append(
                "Hallucination rate is above 15%. Raising the minimum confidence "
                "threshold will force the agent to ask for clarification more often."
            )

        if not suggestions["changes"]:
            suggestions["changes"].append({
                "parameter": "none",
                "current": "-",
                "suggested": "-",
                "reason": "No policy changes recommended — performance is stable",
            })

        return suggestions

    # ─── Report ─────────────────────────────────────────────

    def get_optimization_report(self) -> str:
        """Human-readable optimization summary."""
        health = self.get_cognitive_health()
        suggestions = self.suggest_policy_refinement()

        lines = [
            "# Cognitive Optimization Report",
            f"\nOverall Status: **{health['overall_status'].upper()}**",
            f"Optimization Cycles: {health['optimization_cycles']}",
            "",
            "## Subsystem Health",
        ]

        for name, data in health["subsystems"].items():
            status = data.get("status", "unknown")
            emoji = {"healthy": "✅", "active": "✅", "learning": "📊",
                     "idle": "⏸️", "empty": "📭", "warning": "⚠️",
                     "critical": "🔴"}.get(status, "❓")
            lines.append(f"- {emoji} **{name.replace('_', ' ').title()}**: {status}")
            for k, v in data.items():
                if k != "status":
                    lines.append(f"  - {k}: {v}")

        lines.append("\n## Policy Suggestions")
        for change in suggestions["changes"]:
            lines.append(
                f"- `{change['parameter']}`: {change['current']} → "
                f"{change['suggested']} — {change['reason']}"
            )

        for r in suggestions.get("reasoning", []):
            lines.append(f"\n> {r}")

        return "\n".join(lines)

    def get_stats(self) -> dict:
        """Meta-agent statistics."""
        return {
            "optimization_cycles": self._cycle_count,
            "last_cycle": self._last_cycle.isoformat() if self._last_cycle else None,
            "cognitive_health": self.get_cognitive_health().get("overall_status", "unknown"),
        }
