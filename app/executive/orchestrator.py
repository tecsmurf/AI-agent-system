"""
ExecutiveOrchestrator — Top-level coordination and delegation layer.

Sits above the AgentCoordinator and WorkflowEngine to provide
intelligent routing between:
  1. Simple queries → direct tool/agent
  2. Complex queries → multi-agent coordination
  3. Autonomous goals → workflow engine
  4. Web tasks → browser agent

The executive layer analyzes intent, estimates complexity,
and delegates to the appropriate subsystem.
"""

from __future__ import annotations

import time
import logging
from typing import Optional

from app.agents.coordinator import AgentCoordinator, CoordinatorResult
from app.workflow.engine import WorkflowEngine
from app.workflow.models import WorkflowResult
from app.browser.agent import BrowserAgent
from app.core.registry import ToolRegistry
from app.core.events import EventBus, Event

logger = logging.getLogger("agent.executive")


class ExecutiveDecisionEvent(Event):
    """Emitted when the executive makes a routing decision."""
    event_type: str = "executive_decision"
    route: str = ""
    reason: str = ""
    query: str = ""


class ExecutiveResult:
    """Unified result from any execution path."""

    def __init__(
        self,
        response: str,
        route: str,
        confidence: float = 0.0,
        duration_ms: float = 0.0,
        metadata: dict = None,
    ):
        self.response = response
        self.route = route  # "direct", "agent", "workflow", "browser"
        self.confidence = confidence
        self.duration_ms = duration_ms
        self.metadata = metadata or {}

    def __repr__(self):
        return f"ExecutiveResult(route={self.route}, conf={self.confidence:.0%})"


class ExecutiveOrchestrator:
    """
    Top-level intelligence layer for the AI system.

    Analyzes incoming requests and routes them to the optimal
    execution path:

    - Simple questions → Agent Coordinator (single mode)
    - Complex analysis → Agent Coordinator (parallel/critique)
    - Multi-step goals → Workflow Engine (autonomous)
    - Web tasks → Browser Agent
    """

    def __init__(
        self,
        registry: ToolRegistry,
        coordinator: AgentCoordinator,
        event_bus: EventBus = None,
    ):
        self.registry = registry
        self.coordinator = coordinator
        self.event_bus = event_bus or EventBus()
        self.workflow_engine = WorkflowEngine(registry, coordinator, self.event_bus)
        self._browser: Optional[BrowserAgent] = None
        self._history: list[ExecutiveResult] = []

        logger.info("ExecutiveOrchestrator initialized")

    @property
    def browser(self) -> BrowserAgent:
        """Lazy-init browser agent."""
        if self._browser is None:
            self._browser = BrowserAgent()
        return self._browser

    # ─── Main Entry Point ───────────────────────────────────────

    def execute(self, query: str, context: str = "", mode: str = "auto") -> ExecutiveResult:
        """
        Execute a query through the optimal path.

        Modes:
          - auto: Analyze and route automatically
          - direct: Use agent coordinator directly
          - workflow: Force autonomous workflow
          - browse: Force browser agent
        """
        start = time.time()

        if mode == "workflow":
            result = self._run_workflow(query, context)
        elif mode == "browse":
            result = self._run_browser(query)
        elif mode == "direct":
            result = self._run_coordinator(query, context)
        else:
            # Auto-routing
            result = self._auto_route(query, context)

        result.duration_ms = (time.time() - start) * 1000
        self._history.append(result)
        return result

    # ─── Auto-Routing ───────────────────────────────────────────

    def _auto_route(self, query: str, context: str) -> ExecutiveResult:
        """Analyze query and route to the best execution path."""
        q = query.lower()
        route, reason = self._classify_intent(q)

        self.event_bus.emit(ExecutiveDecisionEvent(
            route=route, reason=reason, query=query[:100],
        ))
        logger.info(f"Executive routing: {route} — {reason}")

        if route == "workflow":
            return self._run_workflow(query, context)
        elif route == "browser":
            return self._run_browser(query)
        else:
            return self._run_coordinator(query, context)

    def _classify_intent(self, query: str) -> tuple[str, str]:
        """Classify query intent to determine routing."""
        q = query.lower()

        # Browser signals
        browser_signals = [
            "browse", "navigate", "visit", "scrape", "website",
            "webpage", "http://", "https://", "www.",
        ]
        if any(s in q for s in browser_signals):
            return "browser", "Query contains web/browser keywords"

        # Workflow signals (multi-step autonomous goals)
        workflow_signals = [
            "research and", "create a report", "build a",
            "investigate", "comprehensive", "step by step",
            "workflow", "autonomous", "execute goal",
            "find and summarize", "collect and analyze",
            "monitor", "generate report", "full analysis",
        ]
        if any(s in q for s in workflow_signals):
            return "workflow", "Query requires multi-step autonomous execution"

        # Long/complex queries → workflow
        if len(query.split()) > 30:
            return "workflow", "Query is complex (30+ words)"

        # Multiple action verbs → workflow
        action_verbs = ["search", "find", "analyze", "compare", "create", "build",
                        "summarize", "evaluate", "write", "generate"]
        verb_count = sum(1 for v in action_verbs if v in q)
        if verb_count >= 3:
            return "workflow", f"Query contains {verb_count} action verbs"

        # Default → coordinator
        return "direct", "Standard query — routing to agent coordinator"

    # ─── Execution Paths ────────────────────────────────────────

    def _run_coordinator(self, query: str, context: str) -> ExecutiveResult:
        """Route through the agent coordinator."""
        coord_result = self.coordinator.run(query, mode="auto", context=context)
        return ExecutiveResult(
            response=coord_result.response,
            route="agent",
            confidence=coord_result.confidence,
            metadata={
                "primary_agent": coord_result.primary_agent,
                "tasks": len(coord_result.tasks),
                "critique": coord_result.critique[:200] if coord_result.critique else None,
            },
        )

    def _run_workflow(self, query: str, context: str) -> ExecutiveResult:
        """Route through the workflow engine for autonomous execution."""
        wf_result = self.workflow_engine.submit_goal(
            description=query,
            context=context,
            max_steps=8,
            timeout_seconds=300,
        )
        return ExecutiveResult(
            response=wf_result.final_response,
            route="workflow",
            confidence=wf_result.confidence,
            metadata={
                "workflow_id": wf_result.workflow_id,
                "steps_completed": wf_result.steps_completed,
                "steps_total": wf_result.steps_total,
                "plan_versions": wf_result.plan_versions,
                "step_summaries": wf_result.step_summaries,
            },
        )

    def _run_browser(self, query: str) -> ExecutiveResult:
        """Route through the browser agent."""
        try:
            content = self.browser.execute_action(query)
            session = self.browser.get_session_summary()
            return ExecutiveResult(
                response=content,
                route="browser",
                confidence=0.75,
                metadata={
                    "backend": session["backend"],
                    "url": session["current_url"],
                    "title": session["current_title"],
                    "actions": session["actions_performed"],
                },
            )
        except Exception as e:
            logger.error(f"Browser execution failed: {e}")
            return ExecutiveResult(
                response=f"Browser action failed: {e}",
                route="browser",
                confidence=0.0,
                metadata={"error": str(e)},
            )

    # ─── Info ───────────────────────────────────────────────────

    def get_stats(self) -> dict:
        """Get executive orchestrator statistics."""
        route_counts = {}
        for r in self._history:
            route_counts[r.route] = route_counts.get(r.route, 0) + 1

        return {
            "total_executions": len(self._history),
            "route_distribution": route_counts,
            "workflow_stats": self.workflow_engine.get_stats(),
            "coordinator_stats": self.coordinator.get_stats(),
            "avg_confidence": round(
                sum(r.confidence for r in self._history) / len(self._history), 2
            ) if self._history else 0,
        }

    def get_history(self, limit: int = 10) -> list[dict]:
        """Get recent execution history."""
        return [
            {
                "route": r.route,
                "confidence": f"{r.confidence:.0%}",
                "duration_ms": round(r.duration_ms, 0),
                "response_preview": r.response[:80] + "..." if len(r.response) > 80 else r.response,
            }
            for r in self._history[-limit:]
        ]
