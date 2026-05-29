"""
CoderAgent — Specialist for code-related queries.

Handles code generation, explanation, debugging, and analysis.
"""

from __future__ import annotations

import time
import logging

from app.agents.base import BaseSpecialist
from app.agents.protocols import AgentTask, AgentCapability
from app.core.registry import ToolRegistry

logger = logging.getLogger("agent.specialists.coder")


class CoderAgent(BaseSpecialist):
    """Specialist agent for code generation, explanation, and debugging."""

    def __init__(self, registry: ToolRegistry):
        super().__init__(registry)

    @property
    def capability(self) -> AgentCapability:
        return AgentCapability(
            name="Coder",
            role="coding",
            description="Writes, explains, debugs, and analyzes code across programming languages",
            specialties=[
                "code", "program", "function", "class", "script",
                "python", "javascript", "debug", "fix", "implement",
                "algorithm", "write code", "syntax", "error", "bug",
                "api", "database", "sql", "html", "css",
            ],
            preferred_tools=["answer", "calculate"],
            confidence_threshold=0.7,
            max_steps=3,
        )

    def execute(self, task: AgentTask) -> AgentTask:
        start = time.time()
        task.status = "running"
        task.assigned_to = self.capability.name

        try:
            prompt = f"""You are an Expert Software Engineer. You write clean, efficient, well-documented code.

Task: {task.query}
{f"Context: {task.context}" if task.context else ""}

Requirements:
- Write production-quality code
- Include comments explaining key logic
- Handle edge cases
- Use best practices for the language

Provide your response:"""

            task.result = self._call_llm(prompt)
            task.confidence = 0.80
            task.status = "completed"

        except Exception as e:
            task.result = f"Coding failed: {e}"
            task.status = "failed"
            task.confidence = 0.0

        task.duration_ms = (time.time() - start) * 1000
        logger.info(f"Coder completed: {task.query[:50]} (conf={task.confidence:.2f})")
        return task
