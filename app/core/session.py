"""
SessionManager — Manages conversational sessions and context windows.

Each agent run creates a session. The session tracks interaction history
so the agent can maintain conversational continuity.
"""

from __future__ import annotations

import uuid
import logging
from datetime import datetime, timezone

from app.config import SESSION_CONTEXT_WINDOW
from app.models import MemoryEntry

logger = logging.getLogger("agent.session")


class SessionManager:
    """
    Manages agent sessions for conversational continuity.

    Each session has a unique ID and tracks the interaction history
    within that session. The context window limits how many past
    interactions are included in LLM prompts.
    """

    def __init__(self, context_window: int = SESSION_CONTEXT_WINDOW):
        self.context_window = context_window
        self._current_session_id: str | None = None

    def create_session(self) -> str:
        """Create a new session and return its ID."""
        self._current_session_id = str(uuid.uuid4())[:8]
        logger.info(f"Created session: {self._current_session_id}")
        return self._current_session_id

    @property
    def current_session_id(self) -> str:
        """Get the current session ID, creating one if needed."""
        if not self._current_session_id:
            return self.create_session()
        return self._current_session_id

    def build_context_prompt(self, history: list[MemoryEntry]) -> str:
        """
        Build a context block from session history for LLM prompts.

        Takes the last N interactions and formats them as a conversation
        history that gives the LLM awareness of previous exchanges.
        """
        if not history:
            return ""

        # Take only the context window
        recent = history[-self.context_window:]

        lines = ["Previous conversation context:"]
        for entry in recent:
            lines.append(f"User: {entry.query}")
            # Truncate long responses for context
            response_preview = entry.response[:200]
            if len(entry.response) > 200:
                response_preview += "..."
            lines.append(f"Agent: {response_preview}")
            lines.append("")

        return "\n".join(lines)
