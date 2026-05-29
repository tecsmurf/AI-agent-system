"""
EventBus — Decoupled event-driven communication system.

Enables components to communicate without direct coupling.
Components emit events, and any number of listeners can react.
"""

from __future__ import annotations

import logging
from typing import Callable, Any
from datetime import datetime, timezone
from collections import defaultdict

from pydantic import BaseModel, Field

logger = logging.getLogger("agent.events")


# ─── Event Types ────────────────────────────────────────────────

class Event(BaseModel):
    """Base event class."""
    event_type: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: dict[str, Any] = Field(default_factory=dict)


class ToolExecutedEvent(Event):
    """Emitted after a tool completes execution."""
    event_type: str = "tool_executed"
    tool_name: str = ""
    query: str = ""
    success: bool = True
    latency_ms: float = 0.0


class MemoryStoredEvent(Event):
    """Emitted when an interaction is stored in memory."""
    event_type: str = "memory_stored"
    query: str = ""
    tool_used: str = ""


class ReflectionCompletedEvent(Event):
    """Emitted after the reflection engine evaluates a result."""
    event_type: str = "reflection_completed"
    is_useful: bool = True
    quality_score: float = 0.0
    action: str = "accept"


class StateChangedEvent(Event):
    """Emitted when the agent's state machine transitions."""
    event_type: str = "state_changed"
    from_state: str = ""
    to_state: str = ""


class QueryReceivedEvent(Event):
    """Emitted when a new user query is received."""
    event_type: str = "query_received"
    query: str = ""
    session_id: str = ""


class ErrorOccurredEvent(Event):
    """Emitted when an error occurs anywhere in the system."""
    event_type: str = "error_occurred"
    error_message: str = ""
    component: str = ""


# ─── Event Bus ──────────────────────────────────────────────────

class EventBus:
    """
    Central event bus for decoupled component communication.

    Components subscribe to event types and get notified when
    those events are emitted, without needing direct references.

    Usage:
        bus = EventBus()
        bus.subscribe("tool_executed", my_handler)
        bus.emit(ToolExecutedEvent(tool_name="search", ...))
    """

    def __init__(self):
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)
        self._history: list[Event] = []
        self._max_history = 1000

    def subscribe(self, event_type: str, handler: Callable) -> None:
        """Subscribe a handler to an event type."""
        self._subscribers[event_type].append(handler)
        logger.debug(f"Subscribed to '{event_type}': {handler.__name__}")

    def unsubscribe(self, event_type: str, handler: Callable) -> None:
        """Unsubscribe a handler from an event type."""
        if handler in self._subscribers[event_type]:
            self._subscribers[event_type].remove(handler)

    def emit(self, event: Event) -> None:
        """Emit an event to all subscribers of its type."""
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]

        handlers = self._subscribers.get(event.event_type, [])
        for handler in handlers:
            try:
                handler(event)
            except Exception as e:
                logger.error(f"Event handler {handler.__name__} failed: {e}")

        logger.debug(f"Emitted '{event.event_type}' → {len(handlers)} handlers")

    def get_history(self, event_type: str | None = None, limit: int = 50) -> list[Event]:
        """Get event history, optionally filtered by type."""
        events = self._history
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        return events[-limit:]

    def clear_history(self) -> None:
        """Clear the event history."""
        self._history.clear()

    def __repr__(self) -> str:
        total = sum(len(h) for h in self._subscribers.values())
        return f"EventBus(event_types={len(self._subscribers)}, handlers={total})"
