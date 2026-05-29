"""
AgentCoordinator — Orchestrates multi-agent workflows.

The coordinator:
  1. Receives a query
  2. Analyzes which specialist(s) should handle it
  3. Delegates to the best agent(s)
  4. Optionally runs Critic for quality evaluation
  5. Merges results and returns the best response
"""

from __future__ import annotations

import time
import logging
from typing import Optional

from app.agents.base import BaseSpecialist
from app.agents.protocols import AgentTask, AgentMessage, AgentCapability
from app.agents.researcher import ResearcherAgent
from app.agents.coder import CoderAgent
from app.agents.critic import CriticAgent
from app.agents.analyst import AnalystAgent
from app.core.registry import ToolRegistry
from app.core.events import EventBus, Event
from app.provider import chat

logger = logging.getLogger("agent.coordinator")


class AgentDelegatedEvent(Event):
    """Emitted when a task is delegated to a specialist."""
    event_type: str = "agent_delegated"
    agent_name: str = ""
    task_id: str = ""
    query: str = ""


class AgentCompletedEvent(Event):
    """Emitted when a specialist completes a task."""
    event_type: str = "agent_completed"
    agent_name: str = ""
    task_id: str = ""
    confidence: float = 0.0
    duration_ms: float = 0.0


class CoordinatorResult:
    """The final output from the coordinator's multi-agent workflow."""

    def __init__(
        self,
        response: str,
        primary_agent: str,
        confidence: float,
        tasks: list[AgentTask],
        critique: Optional[str] = None,
        total_duration_ms: float = 0.0,
    ):
        self.response = response
        self.primary_agent = primary_agent
        self.confidence = confidence
        self.tasks = tasks
        self.critique = critique
        self.total_duration_ms = total_duration_ms

    def __repr__(self):
        return f"CoordinatorResult(agent={self.primary_agent}, conf={self.confidence:.2f})"


class AgentCoordinator:
    """
    Orchestrates specialist agents to handle complex queries.

    Modes:
      - single: Route to the best specialist
      - parallel: Run multiple specialists and merge results
      - critique: Run a specialist + have the Critic evaluate
    """

    def __init__(self, registry: ToolRegistry, event_bus: EventBus = None):
        self.registry = registry
        self.event_bus = event_bus or EventBus()

        # Initialize all specialist agents
        self._agents: dict[str, BaseSpecialist] = {
            "researcher": ResearcherAgent(registry),
            "coder": CoderAgent(registry),
            "critic": CriticAgent(registry),
            "analyst": AnalystAgent(registry),
        }

        self._task_history: list[AgentTask] = []
        logger.info(f"Coordinator initialized with {len(self._agents)} specialists")

    # ─── Agent Selection ────────────────────────────────────────

    def _select_agent(self, query: str) -> tuple[str, BaseSpecialist]:
        """Select the best specialist for a query based on keyword matching."""
        scores: list[tuple[float, str, BaseSpecialist]] = []
        for name, agent in self._agents.items():
            if name == "critic":
                continue  # Critic doesn't handle primary queries
            score = agent.can_handle(query)
            scores.append((score, name, agent))

        scores.sort(key=lambda x: x[0], reverse=True)

        if scores and scores[0][0] > 0:
            return scores[0][1], scores[0][2]

        # Default to researcher for general queries
        return "researcher", self._agents["researcher"]

    def _select_multiple(self, query: str, max_agents: int = 2) -> list[tuple[str, BaseSpecialist]]:
        """Select multiple relevant specialists for parallel execution."""
        scores = []
        for name, agent in self._agents.items():
            if name == "critic":
                continue
            score = agent.can_handle(query)
            if score > 0:
                scores.append((score, name, agent))

        scores.sort(key=lambda x: x[0], reverse=True)
        selected = [(name, agent) for _, name, agent in scores[:max_agents]]

        if not selected:
            selected = [("researcher", self._agents["researcher"])]

        return selected

    # ─── Execution Modes ────────────────────────────────────────

    def run_single(self, query: str, context: str = "") -> CoordinatorResult:
        """Route to the single best specialist agent."""
        start = time.time()
        name, agent = self._select_agent(query)

        task = AgentTask(
            query=query,
            task_type=agent.capability.role,
            context=context,
        )

        # Emit delegation event
        self.event_bus.emit(AgentDelegatedEvent(
            agent_name=name, task_id=task.id, query=query[:100],
        ))

        completed = agent.execute(task)
        self._task_history.append(completed)

        # Emit completion event
        self.event_bus.emit(AgentCompletedEvent(
            agent_name=name, task_id=task.id,
            confidence=completed.confidence, duration_ms=completed.duration_ms,
        ))

        return CoordinatorResult(
            response=completed.result,
            primary_agent=name,
            confidence=completed.confidence,
            tasks=[completed],
            total_duration_ms=(time.time() - start) * 1000,
        )

    def run_with_critique(self, query: str, context: str = "") -> CoordinatorResult:
        """Run a specialist + have the Critic evaluate the response."""
        start = time.time()
        name, agent = self._select_agent(query)

        # Step 1: Primary agent executes
        task = AgentTask(query=query, task_type=agent.capability.role, context=context)
        self.event_bus.emit(AgentDelegatedEvent(
            agent_name=name, task_id=task.id, query=query[:100],
        ))
        completed = agent.execute(task)
        self._task_history.append(completed)

        # Step 2: Critic evaluates
        critic = self._agents["critic"]
        critique_task = critic.evaluate_response(query, completed.result)
        self._task_history.append(critique_task)
        self.event_bus.emit(AgentCompletedEvent(
            agent_name="critic", task_id=critique_task.id,
            confidence=critique_task.confidence, duration_ms=critique_task.duration_ms,
        ))

        return CoordinatorResult(
            response=completed.result,
            primary_agent=name,
            confidence=completed.confidence,
            tasks=[completed, critique_task],
            critique=critique_task.result,
            total_duration_ms=(time.time() - start) * 1000,
        )

    def run_parallel(self, query: str, context: str = "") -> CoordinatorResult:
        """Run multiple specialists in parallel and merge the best results."""
        start = time.time()
        selected = self._select_multiple(query)
        tasks = []

        for name, agent in selected:
            task = AgentTask(query=query, task_type=agent.capability.role, context=context)
            self.event_bus.emit(AgentDelegatedEvent(
                agent_name=name, task_id=task.id, query=query[:100],
            ))
            completed = agent.execute(task)
            tasks.append(completed)
            self._task_history.append(completed)
            self.event_bus.emit(AgentCompletedEvent(
                agent_name=name, task_id=task.id,
                confidence=completed.confidence, duration_ms=completed.duration_ms,
            ))

        # Pick the best result (highest confidence)
        best = max(tasks, key=lambda t: t.confidence)

        # If multiple results, merge context
        if len(tasks) > 1:
            merge_prompt = f"""You have received responses from multiple AI specialists for this question: "{query}"

"""
            for t in tasks:
                merge_prompt += f"### {t.assigned_to} (confidence: {t.confidence:.0%}):\n{t.result[:800]}\n\n"

            merge_prompt += "Synthesize the best parts of each response into a single, comprehensive answer:"

            try:
                merged = chat(merge_prompt)
                return CoordinatorResult(
                    response=merged,
                    primary_agent="merged",
                    confidence=max(t.confidence for t in tasks),
                    tasks=tasks,
                    total_duration_ms=(time.time() - start) * 1000,
                )
            except Exception:
                pass  # Fall through to best single result

        return CoordinatorResult(
            response=best.result,
            primary_agent=best.assigned_to,
            confidence=best.confidence,
            tasks=tasks,
            total_duration_ms=(time.time() - start) * 1000,
        )

    # ─── Smart Router ───────────────────────────────────────────

    def run(self, query: str, mode: str = "auto", context: str = "") -> CoordinatorResult:
        """
        Smart entry point — auto-selects the best execution mode.

        Modes:
          - auto: Chooses based on query complexity
          - single: Route to best specialist
          - parallel: Run multiple specialists
          - critique: Run specialist + critic evaluation
        """
        if mode == "single":
            return self.run_single(query, context)
        if mode == "parallel":
            return self.run_parallel(query, context)
        if mode == "critique":
            return self.run_with_critique(query, context)

        # Auto mode: analyze query to decide
        q = query.lower()
        complexity_signals = ["compare", "versus", "vs", "analyze", "pros and cons",
                              "trade-off", "best approach", "differences"]
        review_signals = ["review", "evaluate", "critique", "check", "improve"]

        if any(s in q for s in review_signals):
            return self.run_with_critique(query, context)
        if any(s in q for s in complexity_signals):
            return self.run_parallel(query, context)

        return self.run_single(query, context)

    # ─── Info ───────────────────────────────────────────────────

    def list_agents(self) -> list[AgentCapability]:
        """List all available specialist agents and their capabilities."""
        return [agent.capability for agent in self._agents.values()]

    def get_stats(self) -> dict:
        """Get coordinator statistics."""
        if not self._task_history:
            return {"total_tasks": 0, "agents": len(self._agents)}

        completed = [t for t in self._task_history if t.status == "completed"]
        agent_counts = {}
        for t in self._task_history:
            agent_counts[t.assigned_to] = agent_counts.get(t.assigned_to, 0) + 1

        return {
            "total_tasks": len(self._task_history),
            "completed": len(completed),
            "failed": len(self._task_history) - len(completed),
            "avg_confidence": round(
                sum(t.confidence for t in completed) / len(completed), 2
            ) if completed else 0,
            "avg_duration_ms": round(
                sum(t.duration_ms for t in completed) / len(completed), 1
            ) if completed else 0,
            "agent_usage": agent_counts,
            "agents": len(self._agents),
        }
