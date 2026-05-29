"""
ResearcherAgent — Specialist for information gathering and fact-finding.

Uses search tools and knowledge providers to find accurate information.
"""

from __future__ import annotations

import time
import logging

from app.agents.base import BaseSpecialist
from app.agents.protocols import AgentTask, AgentCapability
from app.core.registry import ToolRegistry

logger = logging.getLogger("agent.specialists.researcher")


class ResearcherAgent(BaseSpecialist):
    """Specialist agent for research, fact-finding, and knowledge retrieval."""

    def __init__(self, registry: ToolRegistry):
        super().__init__(registry)

    @property
    def capability(self) -> AgentCapability:
        return AgentCapability(
            name="Researcher",
            role="research",
            description="Gathers information from external sources, finds facts, and retrieves knowledge",
            specialties=[
                "search", "find", "what is", "who is", "explain",
                "define", "look up", "research", "information", "tell me about",
                "history", "wikipedia", "facts",
            ],
            preferred_tools=["search", "answer"],
            confidence_threshold=0.6,
            max_steps=3,
        )

    def execute(self, task: AgentTask) -> AgentTask:
        start = time.time()
        task.status = "running"
        task.assigned_to = self.capability.name

        try:
            # Try search tool first
            search_result = self._use_tool("search", task.query)

            if search_result and len(search_result) > 50:
                # Got good results from search
                if task.context:
                    prompt = f"""You are a Research Specialist. Based on the following search results and context, provide a comprehensive answer.

Context: {task.context}

Search Results:
{search_result[:2000]}

Question: {task.query}

Provide a clear, well-structured research response:"""
                    task.result = self._call_llm(prompt)
                else:
                    task.result = search_result
                task.confidence = 0.85
            else:
                # Fallback to LLM knowledge
                prompt = f"""You are a Research Specialist. Provide a detailed, factual answer.

Question: {task.query}
{f"Context: {task.context}" if task.context else ""}

Provide an accurate, well-researched response:"""
                task.result = self._call_llm(prompt)
                task.confidence = 0.65

            task.status = "completed"
        except Exception as e:
            task.result = f"Research failed: {e}"
            task.status = "failed"
            task.confidence = 0.0

        task.duration_ms = (time.time() - start) * 1000
        logger.info(f"Researcher completed: {task.query[:50]} (conf={task.confidence:.2f})")
        return task
