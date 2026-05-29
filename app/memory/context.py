"""
ContextBuilder — Builds LLM context from memory and session history.

Responsible for assembling the right amount of past context
to include in LLM prompts for conversational awareness.
"""

from __future__ import annotations

import logging

from app.models import MemoryEntry
from app.config import SESSION_CONTEXT_WINDOW

logger = logging.getLogger("agent.context")


class ContextBuilder:
    """
    Builds context strings from memory entries for LLM prompts.

    Controls how much history is included to avoid overwhelming
    the LLM context window while maintaining conversational flow.
    """

    def __init__(self, window_size: int = SESSION_CONTEXT_WINDOW):
        self.window_size = window_size

    def build_conversation_context(self, history: list[MemoryEntry]) -> str:
        """
        Build a conversation context block from recent interactions.

        Returns a formatted string suitable for injection into LLM prompts.
        """
        if not history:
            return ""

        recent = history[-self.window_size:]
        lines = ["[Previous Conversation]"]

        for entry in recent:
            lines.append(f"User: {entry.query}")
            # Truncate to avoid context overflow
            resp = entry.response[:300]
            if len(entry.response) > 300:
                resp += "..."
            lines.append(f"Agent ({entry.tool_used}): {resp}")
            lines.append("")

        return "\n".join(lines)

    def build_memory_context(self, relevant_entries: list[MemoryEntry]) -> str:
        """
        Build a memory context block from semantically relevant entries.

        Used when the agent recalls past knowledge to answer a query.
        """
        if not relevant_entries:
            return ""

        lines = ["[Relevant Past Knowledge]"]
        for entry in relevant_entries[:5]:
            lines.append(f"- Q: {entry.query}")
            lines.append(f"  A: {entry.response[:200]}")
            lines.append("")

        return "\n".join(lines)

    def build_full_context(
        self,
        session_history: list[MemoryEntry],
        relevant_memory: list[MemoryEntry] | None = None,
    ) -> str:
        """Combine conversation context and relevant memory into one block."""
        parts = []

        conv = self.build_conversation_context(session_history)
        if conv:
            parts.append(conv)

        if relevant_memory:
            mem = self.build_memory_context(relevant_memory)
            if mem:
                parts.append(mem)

        return "\n\n".join(parts)
