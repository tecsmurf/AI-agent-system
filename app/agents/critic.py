"""
CriticAgent — Specialist for evaluating and critiquing outputs.

Reviews responses from other agents, identifies weaknesses,
suggests improvements, and scores quality.
"""

from __future__ import annotations

import time
import logging

from app.agents.base import BaseSpecialist
from app.agents.protocols import AgentTask, AgentCapability
from app.core.registry import ToolRegistry

logger = logging.getLogger("agent.specialists.critic")


class CriticAgent(BaseSpecialist):
    """Specialist agent for evaluating quality and providing critiques."""

    def __init__(self, registry: ToolRegistry):
        super().__init__(registry)

    @property
    def capability(self) -> AgentCapability:
        return AgentCapability(
            name="Critic",
            role="critique",
            description="Evaluates responses for accuracy, completeness, and quality. Identifies weaknesses and suggests improvements.",
            specialties=[
                "review", "evaluate", "critique", "improve", "check",
                "verify", "validate", "feedback", "quality", "better",
                "wrong", "correct", "accurate", "missing",
            ],
            preferred_tools=["answer"],
            confidence_threshold=0.6,
            max_steps=2,
        )

    def execute(self, task: AgentTask) -> AgentTask:
        start = time.time()
        task.status = "running"
        task.assigned_to = self.capability.name

        try:
            prompt = f"""You are a Critical Evaluation Specialist. Your job is to evaluate the quality, accuracy, and completeness of a response.

{f"Original Question: {task.query}" if task.query else ""}
{f"Response to Evaluate: {task.context}" if task.context else f"Topic: {task.query}"}

Evaluate and provide:
1. **Quality Score**: (1-10 scale)
2. **Strengths**: What was done well
3. **Weaknesses**: What could be improved
4. **Missing Elements**: What was left out
5. **Improved Version**: A better response (if applicable)

Your evaluation:"""

            task.result = self._call_llm(prompt)
            task.confidence = 0.75
            task.status = "completed"

        except Exception as e:
            task.result = f"Critique failed: {e}"
            task.status = "failed"
            task.confidence = 0.0

        task.duration_ms = (time.time() - start) * 1000
        logger.info(f"Critic completed: {task.query[:50]} (conf={task.confidence:.2f})")
        return task

    def evaluate_response(self, query: str, response: str) -> AgentTask:
        """Convenience method to critique a specific response."""
        task = AgentTask(
            query=query,
            task_type="critique",
            context=response[:2000],
        )
        return self.execute(task)
