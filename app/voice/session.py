"""
VoiceSession — State machine for voice interaction lifecycle.

Manages the complete lifecycle of a voice interaction:
    IDLE → LISTENING → TRANSCRIBING → THINKING → EXECUTING → SPEAKING → IDLE

Also supports terminal/error states:
    CANCELLED, ERROR, TIMEOUT, INTERRUPTED

Each state transition is validated, logged, and observable via callbacks.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional

logger = logging.getLogger("agent.voice.session")


class SessionState(Enum):
    """States in the voice session lifecycle."""
    IDLE = "idle"
    LISTENING = "listening"
    TRANSCRIBING = "transcribing"
    THINKING = "thinking"
    EXECUTING = "executing"
    SPEAKING = "speaking"
    CANCELLED = "cancelled"
    ERROR = "error"
    TIMEOUT = "timeout"
    INTERRUPTED = "interrupted"


# ── Valid state transitions ──────────────────────────────────────
# Maps current_state → set of allowed next states

VALID_TRANSITIONS: dict[SessionState, set[SessionState]] = {
    SessionState.IDLE: {
        SessionState.LISTENING,
        SessionState.ERROR,
    },
    SessionState.LISTENING: {
        SessionState.TRANSCRIBING,
        SessionState.IDLE,           # No speech detected → back to idle
        SessionState.CANCELLED,
        SessionState.TIMEOUT,
        SessionState.ERROR,
    },
    SessionState.TRANSCRIBING: {
        SessionState.THINKING,
        SessionState.IDLE,           # Empty transcription
        SessionState.CANCELLED,
        SessionState.ERROR,
    },
    SessionState.THINKING: {
        SessionState.EXECUTING,
        SessionState.SPEAKING,       # Direct response (no tool needed)
        SessionState.CANCELLED,
        SessionState.ERROR,
    },
    SessionState.EXECUTING: {
        SessionState.SPEAKING,
        SessionState.THINKING,       # Re-think after tool result
        SessionState.CANCELLED,
        SessionState.ERROR,
    },
    SessionState.SPEAKING: {
        SessionState.IDLE,
        SessionState.LISTENING,      # Continuous mode → listen again
        SessionState.INTERRUPTED,
        SessionState.CANCELLED,
        SessionState.ERROR,
    },
    # Terminal states can only go back to IDLE
    SessionState.CANCELLED: {
        SessionState.IDLE,
        SessionState.LISTENING,
    },
    SessionState.ERROR: {
        SessionState.IDLE,
        SessionState.LISTENING,
    },
    SessionState.TIMEOUT: {
        SessionState.IDLE,
        SessionState.LISTENING,
    },
    SessionState.INTERRUPTED: {
        SessionState.IDLE,
        SessionState.LISTENING,
    },
}


@dataclass
class StateTransition:
    """Record of a state transition."""
    from_state: SessionState
    to_state: SessionState
    timestamp: float = field(default_factory=time.time)
    reason: str = ""
    metadata: dict = field(default_factory=dict)


@dataclass
class SessionMetrics:
    """Performance metrics for a voice session."""
    session_start: float = 0.0
    listening_start: float = 0.0
    transcription_start: float = 0.0
    thinking_start: float = 0.0
    execution_start: float = 0.0
    speaking_start: float = 0.0
    session_end: float = 0.0

    # Durations (computed)
    @property
    def listen_duration(self) -> float:
        if self.listening_start and self.transcription_start:
            return self.transcription_start - self.listening_start
        return 0.0

    @property
    def transcription_duration(self) -> float:
        if self.transcription_start and self.thinking_start:
            return self.thinking_start - self.transcription_start
        return 0.0

    @property
    def thinking_duration(self) -> float:
        start = self.thinking_start
        end = self.execution_start or self.speaking_start
        if start and end:
            return end - start
        return 0.0

    @property
    def execution_duration(self) -> float:
        if self.execution_start and self.speaking_start:
            return self.speaking_start - self.execution_start
        return 0.0

    @property
    def time_to_first_audio(self) -> float:
        """TTFA — most important latency metric for Jarvis."""
        if self.listening_start and self.speaking_start:
            return self.speaking_start - self.listening_start
        return 0.0

    @property
    def total_duration(self) -> float:
        if self.session_start and self.session_end:
            return self.session_end - self.session_start
        return 0.0

    def to_dict(self) -> dict:
        return {
            "listen_ms": round(self.listen_duration * 1000, 1),
            "transcription_ms": round(self.transcription_duration * 1000, 1),
            "thinking_ms": round(self.thinking_duration * 1000, 1),
            "execution_ms": round(self.execution_duration * 1000, 1),
            "ttfa_ms": round(self.time_to_first_audio * 1000, 1),
            "total_ms": round(self.total_duration * 1000, 1),
        }


class VoiceSession:
    """
    Manages the state machine for a single voice interaction.

    Enforces valid state transitions, tracks timing metrics,
    and emits events for state changes.

    Usage:
        session = VoiceSession()

        session.transition_to(SessionState.LISTENING)
        session.transition_to(SessionState.TRANSCRIBING)
        session.transition_to(SessionState.THINKING, reason="Processing command")
        session.transition_to(SessionState.SPEAKING)
        session.transition_to(SessionState.IDLE)

        print(session.metrics.time_to_first_audio)
    """

    def __init__(
        self,
        session_id: Optional[str] = None,
        timeout_seconds: float = 30.0,
        auto_listen: bool = False,
    ):
        self.session_id = session_id or str(uuid.uuid4())[:8]
        self.timeout_seconds = timeout_seconds
        self.auto_listen = auto_listen   # Return to LISTENING after SPEAKING

        self._state = SessionState.IDLE
        self._metrics = SessionMetrics()
        self._transitions: list[StateTransition] = []
        self._callbacks: list[Callable[[StateTransition], None]] = []
        self._lock = threading.Lock()

        # Context for the current interaction
        self._transcript: str = ""
        self._response: str = ""
        self._error: Optional[str] = None
        self._command: Optional[str] = None

    @property
    def state(self) -> SessionState:
        """Current session state."""
        return self._state

    @property
    def metrics(self) -> SessionMetrics:
        """Session performance metrics."""
        return self._metrics

    @property
    def transcript(self) -> str:
        return self._transcript

    @transcript.setter
    def transcript(self, value: str):
        self._transcript = value

    @property
    def response(self) -> str:
        return self._response

    @response.setter
    def response(self, value: str):
        self._response = value

    @property
    def error(self) -> Optional[str]:
        return self._error

    @property
    def command(self) -> Optional[str]:
        return self._command

    @command.setter
    def command(self, value: str):
        self._command = value

    def transition_to(
        self,
        new_state: SessionState,
        reason: str = "",
        metadata: Optional[dict] = None,
    ) -> bool:
        """
        Transition to a new state.

        Args:
            new_state: Target state.
            reason: Human-readable reason for the transition.
            metadata: Additional context for the transition.

        Returns:
            True if transition was valid and applied, False otherwise.

        Raises:
            InvalidTransitionError: If the transition is not valid.
        """
        with self._lock:
            allowed = VALID_TRANSITIONS.get(self._state, set())
            if new_state not in allowed:
                logger.warning(
                    f"Invalid transition: {self._state.value} → {new_state.value} "
                    f"(allowed: {[s.value for s in allowed]})"
                )
                return False

            old_state = self._state
            self._state = new_state

            # Record timing
            now = time.time()
            self._record_timing(new_state, now)

            # Record transition
            transition = StateTransition(
                from_state=old_state,
                to_state=new_state,
                timestamp=now,
                reason=reason,
                metadata=metadata or {},
            )
            self._transitions.append(transition)

            logger.debug(
                f"Session [{self.session_id}]: "
                f"{old_state.value} → {new_state.value}"
                f"{f' ({reason})' if reason else ''}"
            )

        # Notify callbacks (outside lock)
        for callback in self._callbacks:
            try:
                callback(transition)
            except Exception as e:
                logger.error(f"Session callback error: {e}")

        return True

    def _record_timing(self, state: SessionState, timestamp: float):
        """Record timing for the new state."""
        if state == SessionState.LISTENING:
            if self._metrics.session_start == 0:
                self._metrics.session_start = timestamp
            self._metrics.listening_start = timestamp
        elif state == SessionState.TRANSCRIBING:
            self._metrics.transcription_start = timestamp
        elif state == SessionState.THINKING:
            self._metrics.thinking_start = timestamp
        elif state == SessionState.EXECUTING:
            self._metrics.execution_start = timestamp
        elif state == SessionState.SPEAKING:
            self._metrics.speaking_start = timestamp
        elif state in (SessionState.IDLE, SessionState.CANCELLED,
                       SessionState.ERROR, SessionState.TIMEOUT,
                       SessionState.INTERRUPTED):
            self._metrics.session_end = timestamp

    def cancel(self, reason: str = "User cancelled"):
        """Cancel the current session."""
        self.transition_to(SessionState.CANCELLED, reason=reason)

    def error(self, error_message: str):
        """Transition to error state."""
        self._error = error_message
        self.transition_to(SessionState.ERROR, reason=error_message)

    def timeout(self):
        """Transition to timeout state."""
        self.transition_to(SessionState.TIMEOUT, reason="Session timed out")

    def interrupt(self, reason: str = "User interrupted"):
        """Interrupt current activity (e.g., barge-in during speech)."""
        if self._state == SessionState.SPEAKING:
            self.transition_to(SessionState.INTERRUPTED, reason=reason)
        elif self._state in (SessionState.THINKING, SessionState.EXECUTING):
            self.cancel(reason)

    def reset(self):
        """Reset session to initial state for a new interaction."""
        with self._lock:
            self._state = SessionState.IDLE
            self._metrics = SessionMetrics()
            self._transitions.clear()
            self._transcript = ""
            self._response = ""
            self._error = None
            self._command = None

    def on_transition(self, callback: Callable[[StateTransition], None]):
        """Register a callback for state transitions."""
        self._callbacks.append(callback)

    def remove_callback(self, callback: Callable):
        """Remove a previously registered callback."""
        self._callbacks = [cb for cb in self._callbacks if cb is not callback]

    @property
    def is_active(self) -> bool:
        """Whether the session is in an active (non-terminal) state."""
        return self._state not in (
            SessionState.IDLE,
            SessionState.CANCELLED,
            SessionState.ERROR,
            SessionState.TIMEOUT,
            SessionState.INTERRUPTED,
        )

    @property
    def is_terminal(self) -> bool:
        """Whether the session is in a terminal state."""
        return self._state in (
            SessionState.CANCELLED,
            SessionState.ERROR,
            SessionState.TIMEOUT,
            SessionState.INTERRUPTED,
        )

    @property
    def transition_count(self) -> int:
        return len(self._transitions)

    def get_history(self) -> list[dict]:
        """Get transition history."""
        return [
            {
                "from": t.from_state.value,
                "to": t.to_state.value,
                "timestamp": t.timestamp,
                "reason": t.reason,
            }
            for t in self._transitions
        ]

    def get_status(self) -> dict:
        """Return session status."""
        return {
            "session_id": self.session_id,
            "state": self._state.value,
            "is_active": self.is_active,
            "transcript": self._transcript[:100] if self._transcript else "",
            "response": self._response[:100] if self._response else "",
            "error": self._error,
            "transition_count": self.transition_count,
            "metrics": self._metrics.to_dict(),
            "auto_listen": self.auto_listen,
        }
