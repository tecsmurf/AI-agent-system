"""
AgentStateMachine — Explicit execution state management.

Provides controlled state transitions so the agent always
knows exactly what phase of execution it's in.
"""

from __future__ import annotations

import logging
from enum import Enum
from typing import Optional

logger = logging.getLogger("agent.state")


class AgentState(str, Enum):
    """Possible agent execution states."""
    IDLE = "IDLE"
    PREPROCESSING = "PREPROCESSING"
    PLANNING = "PLANNING"
    DECIDING = "DECIDING"
    EXECUTING = "EXECUTING"
    VALIDATING = "VALIDATING"
    REFLECTING = "REFLECTING"
    RETRYING = "RETRYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    AWAITING_INPUT = "AWAITING_INPUT"


# Valid state transitions
VALID_TRANSITIONS: dict[AgentState, set[AgentState]] = {
    AgentState.IDLE:           {AgentState.PREPROCESSING, AgentState.FAILED},
    AgentState.PREPROCESSING:  {AgentState.PLANNING, AgentState.DECIDING, AgentState.FAILED},
    AgentState.PLANNING:       {AgentState.EXECUTING, AgentState.DECIDING, AgentState.FAILED},
    AgentState.DECIDING:       {AgentState.EXECUTING, AgentState.AWAITING_INPUT, AgentState.FAILED},
    AgentState.EXECUTING:      {AgentState.VALIDATING, AgentState.FAILED},
    AgentState.VALIDATING:     {AgentState.REFLECTING, AgentState.COMPLETED, AgentState.RETRYING, AgentState.FAILED},
    AgentState.REFLECTING:     {AgentState.COMPLETED, AgentState.RETRYING, AgentState.FAILED},
    AgentState.RETRYING:       {AgentState.DECIDING, AgentState.EXECUTING, AgentState.FAILED},
    AgentState.COMPLETED:      {AgentState.IDLE},
    AgentState.FAILED:         {AgentState.IDLE},
    AgentState.AWAITING_INPUT: {AgentState.IDLE, AgentState.COMPLETED},
}


class AgentStateMachine:
    """
    Manages agent execution states with validated transitions.

    Ensures the agent follows a valid execution flow and
    provides state history for debugging and visualization.
    """

    def __init__(self, event_bus=None):
        self._state = AgentState.IDLE
        self._history: list[tuple[AgentState, AgentState]] = []
        self._event_bus = event_bus

    @property
    def state(self) -> AgentState:
        """Current agent state."""
        return self._state

    @property
    def is_active(self) -> bool:
        """Whether the agent is currently processing."""
        return self._state not in (AgentState.IDLE, AgentState.COMPLETED, AgentState.FAILED)

    def transition(self, new_state: AgentState) -> None:
        """
        Transition to a new state with validation.

        Raises ValueError if the transition is not valid.
        """
        valid = VALID_TRANSITIONS.get(self._state, set())
        if new_state not in valid:
            raise ValueError(
                f"Invalid transition: {self._state.value} → {new_state.value}. "
                f"Valid targets: {[s.value for s in valid]}"
            )

        old = self._state
        self._state = new_state
        self._history.append((old, new_state))
        logger.debug(f"State: {old.value} → {new_state.value}")

        # Emit event if bus is available
        if self._event_bus:
            from app.core.events import StateChangedEvent
            self._event_bus.emit(StateChangedEvent(
                from_state=old.value,
                to_state=new_state.value,
            ))

    def reset(self) -> None:
        """Reset to IDLE state."""
        self._state = AgentState.IDLE

    def get_history(self) -> list[tuple[str, str]]:
        """Get the state transition history."""
        return [(old.value, new.value) for old, new in self._history]

    def get_execution_flow(self) -> list[str]:
        """Get the ordered list of states visited."""
        if not self._history:
            return [self._state.value]
        flow = [self._history[0][0].value]
        for _, new in self._history:
            flow.append(new.value)
        return flow

    def __repr__(self) -> str:
        return f"StateMachine(state={self._state.value}, transitions={len(self._history)})"
