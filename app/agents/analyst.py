"""
AnalystAgent — Specialist for analytical and comparison tasks.

Handles data analysis, comparisons, pros/cons, and structured reasoning.
"""

from __future__ import annotations

import time
import logging

from app.agents.base import BaseSpecialist
from app.agents.protocols import AgentTask, AgentCapability
from app.core.registry import ToolRegistry

logger = logging.getLogger("agent.specialists.analyst")


class AnalystAgent(BaseSpecialist):
    """Specialist agent for analysis, comparisons, and structured reasoning."""

    def __init__(self, registry: ToolRegistry):
        super().__init__(registry)

    @property
    def capability(self) -> AgentCapability:
        return AgentCapability(
            name="Analyst",
            role="analysis",
            description="Performs structured analysis, comparisons, pros/cons evaluation, and data-driven reasoning",
            specialties=[
                "compare", "analyze", "difference", "pros and cons",
                "advantage", "disadvantage", "versus", "vs",
                "trade-off", "best", "worst", "recommend",
                "statistics", "data", "trend", "pattern",
            ],
            preferred_tools=["answer", "search", "calculate"],
            confidence_threshold=0.65,
            max_steps=3,
        )

    def execute(self, task: AgentTask) -> AgentTask:
        start = time.time()
        task.status = "running"
        task.assigned_to = self.capability.name

        try:
            # Check if math is involved
            math_keywords = {"calculate", "compute", "sum", "average", "percentage"}
            if any(k in task.query.lower() for k in math_keywords):
                calc_result = self._use_tool("calculate", task.query)
                if calc_result and "error" not in calc_result.lower():
                    task.context = f"Calculation result: {calc_result}\n{task.context}"

            prompt = f"""You are a Senior Data Analyst. You provide structured, evidence-based analysis.

Task: {task.query}
{f"Context: {task.context}" if task.context else ""}

Provide a well-structured analysis with:
- Clear sections and headers
- Data-driven observations where possible
- Pros and cons if comparing options
- A clear recommendation or conclusion

Your analysis:"""

            task.result = self._call_llm(prompt)
            task.confidence = 0.78
            task.status = "completed"

        except Exception as e:
            task.result = f"Analysis failed: {e}"
            task.status = "failed"
            task.confidence = 0.0

        task.duration_ms = (time.time() - start) * 1000
        logger.info(f"Analyst completed: {task.query[:50]} (conf={task.confidence:.2f})")
        return task
