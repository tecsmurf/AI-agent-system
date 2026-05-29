"""
BaseSpecialist — Abstract base class for specialized agents.

Every specialist agent inherits from this and implements
its own `execute()` logic with domain-specific behavior.
"""

from __future__ import annotations

import time
import logging
from abc import ABC, abstractmethod
from typing import Optional

from app.agents.protocols import AgentTask, AgentCapability, AgentMessage
from app.core.registry import ToolRegistry
from app.provider import chat

logger = logging.getLogger("agent.specialists")


class BaseSpecialist(ABC):
    """
    Abstract specialist agent.

    Each specialist has:
      - A defined role and system prompt
      - Preferred tools it knows how to use
      - An execute() method for processing tasks
    """

    def __init__(self, registry: ToolRegistry):
        self.registry = registry
        self._message_log: list[AgentMessage] = []

    @property
    @abstractmethod
    def capability(self) -> AgentCapability:
        """Return this agent's capability descriptor."""
        ...

    @abstractmethod
    def execute(self, task: AgentTask) -> AgentTask:
        """Execute a task and return the updated task with results."""
        ...

    def can_handle(self, query: str) -> float:
        """
        Return a confidence score (0-1) for how well this agent
        can handle the given query. Higher = better match.
        """
        q = query.lower()
        score = 0.0
        for keyword in self.capability.specialties:
            if keyword.lower() in q:
                score += 0.3
        return min(1.0, score)

    def _call_llm(self, prompt: str) -> str:
        """Helper to call the LLM via the provider layer."""
        try:
            return chat(prompt)
        except Exception as e:
            logger.error(f"[{self.capability.name}] LLM call failed: {e}")
            return f"Error: {e}"

    def _use_tool(self, tool_name: str, query: str) -> str:
        """Helper to execute a tool from the registry."""
        result = self.registry.execute(tool_name, query)
        if result.success:
            return result.result
        return result.error or "Tool execution failed"

    def log_message(self, msg: AgentMessage) -> None:
        self._message_log.append(msg)

    def __repr__(self) -> str:
        return f"{self.capability.name}Agent(role={self.capability.role})"
