"""
Browser Action Models — Structured types for browser operations.

Defines all the actions the BrowserAgent can perform,
plus the result/state models for tracking browser sessions.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional, Any
from enum import Enum

from pydantic import BaseModel, Field


class BrowserActionType(str, Enum):
    """Types of browser operations."""
    NAVIGATE = "navigate"
    CLICK = "click"
    TYPE = "type"
    SCREENSHOT = "screenshot"
    EXTRACT_TEXT = "extract_text"
    EXTRACT_LINKS = "extract_links"
    WAIT = "wait"
    SCROLL = "scroll"
    FILL_FORM = "fill_form"
    EVALUATE_JS = "evaluate_js"


class BrowserAction(BaseModel):
    """A single browser action to execute."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    action_type: BrowserActionType
    target: str = ""  # URL, selector, or text input
    value: str = ""  # value for type/fill operations
    wait_ms: int = 1000  # wait after action
    description: str = ""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BrowserResult(BaseModel):
    """Result of a browser action."""
    action_id: str
    success: bool = True
    content: str = ""  # extracted text, page title, etc.
    screenshot_path: Optional[str] = None
    links: list[str] = Field(default_factory=list)
    url: str = ""
    title: str = ""
    error: Optional[str] = None
    duration_ms: float = 0.0


class BrowserSession(BaseModel):
    """A browser session with action history."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    actions: list[BrowserAction] = Field(default_factory=list)
    results: list[BrowserResult] = Field(default_factory=list)
    current_url: str = ""
    current_title: str = ""
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def action_count(self) -> int:
        return len(self.actions)

    def get_replay_actions(self) -> list[dict]:
        """Get actions in replay-friendly format."""
        return [
            {
                "type": a.action_type.value,
                "target": a.target,
                "value": a.value,
                "description": a.description,
            }
            for a in self.actions
        ]
