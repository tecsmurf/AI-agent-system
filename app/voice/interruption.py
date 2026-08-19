"""
InterruptionHandler — Barge-in support for Jarvis voice interactions.

Handles user interruptions during TTS speech:
    1. Detects interruption trigger (voice, keyword, button)
    2. Cancels active TTS playback
    3. Drains pending TTS queue
    4. Resets voice session to LISTENING state

Ensures old TTS tasks don't continue playing after interruption.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional

logger = logging.getLogger("agent.voice.interruption")


class InterruptionTrigger(Enum):
    """How the interruption was triggered."""
    VOICE = "voice"           # User spoke during TTS
    KEYWORD = "keyword"       # User said "stop", "cancel", etc.
    BUTTON = "button"         # Physical/UI button press
    API = "api"               # Programmatic interruption
    TIMEOUT = "timeout"       # Response took too long


class InterruptionPolicy(Enum):
    """How to handle the interruption."""
    CANCEL_ALL = "cancel_all"           # Cancel TTS + current task
    CANCEL_SPEECH = "cancel_speech"     # Cancel TTS only, let task finish
    PAUSE = "pause"                     # Pause TTS (resume later)


@dataclass
class InterruptionEvent:
    """Record of an interruption event."""
    trigger: InterruptionTrigger
    policy: InterruptionPolicy
    timestamp: float = field(default_factory=time.time)
    reason: str = ""
    was_speaking: bool = False
    cancelled_jobs: int = 0
    resume_listening: bool = True


# ── Stop words / interrupt phrases ───────────────────────────────

DEFAULT_INTERRUPT_PHRASES = [
    "stop",
    "cancel",
    "shut up",
    "be quiet",
    "enough",
    "nevermind",
    "never mind",
    "hold on",
    "wait",
    "pause",
    "quiet",
    "silence",
    "hush",
    "stop talking",
    "stop speaking",
    "that's enough",
    "ok stop",
    "okay stop",
    "jarvis stop",
    "jarvis cancel",
]


class InterruptionHandler:
    """
    Handles barge-in / user interruption during voice interactions.

    Coordinates between the TTS queue, speaker, and voice session
    to cleanly stop speech and return to a listening state.

    Usage:
        handler = InterruptionHandler(
            tts_queue=tts_queue,
            speaker=speaker,
            session=session,
        )

        # Check if text is an interruption
        if handler.is_interruption("jarvis stop"):
            handler.handle_interruption(
                trigger=InterruptionTrigger.KEYWORD,
                reason="User said stop"
            )
    """

    def __init__(
        self,
        tts_queue=None,
        speaker=None,
        session=None,
        interrupt_phrases: Optional[list[str]] = None,
        default_policy: InterruptionPolicy = InterruptionPolicy.CANCEL_ALL,
        cooldown_seconds: float = 0.5,
    ):
        self._tts_queue = tts_queue
        self._speaker = speaker
        self._session = session

        self._interrupt_phrases = [
            p.lower() for p in (interrupt_phrases or DEFAULT_INTERRUPT_PHRASES)
        ]
        self._default_policy = default_policy
        self._cooldown_seconds = cooldown_seconds

        self._callbacks: list[Callable[[InterruptionEvent], None]] = []
        self._last_interruption: float = 0.0
        self._interruption_count: int = 0
        self._lock = threading.Lock()
        self._history: list[InterruptionEvent] = []
        self._history_max = 50

        logger.info(
            f"InterruptionHandler initialized with "
            f"{len(self._interrupt_phrases)} phrases"
        )

    def is_interruption(self, text: str) -> bool:
        """
        Check if the given text is an interruption command.

        Args:
            text: Transcribed text to check.

        Returns:
            True if the text matches an interruption phrase.
        """
        if not text:
            return False

        text_lower = text.strip().lower()

        # Exact match
        if text_lower in self._interrupt_phrases:
            return True

        # Starts with an interrupt phrase
        for phrase in self._interrupt_phrases:
            if text_lower.startswith(phrase):
                return True

        return False

    def handle_interruption(
        self,
        trigger: InterruptionTrigger = InterruptionTrigger.VOICE,
        policy: Optional[InterruptionPolicy] = None,
        reason: str = "",
        resume_listening: bool = True,
    ) -> InterruptionEvent:
        """
        Execute an interruption.

        Cancels active speech, drains TTS queue, and optionally
        transitions the session back to LISTENING.

        Args:
            trigger: What caused the interruption.
            policy: How to handle it (default: CANCEL_ALL).
            reason: Human-readable reason.
            resume_listening: Whether to start listening again after.

        Returns:
            InterruptionEvent with details.
        """
        now = time.time()
        effective_policy = policy or self._default_policy

        # Cooldown check
        with self._lock:
            if now - self._last_interruption < self._cooldown_seconds:
                logger.debug("Interruption cooldown active, ignoring")
                return InterruptionEvent(
                    trigger=trigger,
                    policy=effective_policy,
                    reason="Cooldown active",
                    cancelled_jobs=0,
                )
            self._last_interruption = now
            self._interruption_count += 1

        was_speaking = False
        cancelled_jobs = 0

        # 1. Cancel current TTS speech
        if self._speaker:
            was_speaking = getattr(self._speaker, "is_speaking", False)
            if was_speaking:
                try:
                    if hasattr(self._speaker, "interrupt"):
                        self._speaker.interrupt()
                    elif hasattr(self._speaker, "cancel"):
                        self._speaker.cancel()
                    logger.debug("Cancelled active speech")
                except Exception as e:
                    logger.error(f"Failed to cancel speech: {e}")

        # 2. Drain TTS queue
        if self._tts_queue:
            try:
                if hasattr(self._tts_queue, "cancel_all"):
                    self._tts_queue.cancel_all()
                    cancelled_jobs = 1  # At least the queue was cleared
                elif hasattr(self._tts_queue, "queue_size"):
                    cancelled_jobs = self._tts_queue.queue_size
                    self._tts_queue.cancel_all()
                logger.debug(f"Drained TTS queue ({cancelled_jobs} jobs)")
            except Exception as e:
                logger.error(f"Failed to drain TTS queue: {e}")

        # 3. Update voice session state
        if self._session and effective_policy in (
            InterruptionPolicy.CANCEL_ALL,
            InterruptionPolicy.CANCEL_SPEECH,
        ):
            try:
                if hasattr(self._session, "interrupt"):
                    self._session.interrupt(reason or "User interrupted")
                if resume_listening and hasattr(self._session, "transition_to"):
                    from app.voice.session import SessionState
                    self._session.transition_to(
                        SessionState.LISTENING,
                        reason="Resuming after interruption",
                    )
            except Exception as e:
                logger.error(f"Failed to update session: {e}")

        # Create event
        event = InterruptionEvent(
            trigger=trigger,
            policy=effective_policy,
            reason=reason,
            was_speaking=was_speaking,
            cancelled_jobs=cancelled_jobs,
            resume_listening=resume_listening,
        )

        # Record history
        self._history.append(event)
        if len(self._history) > self._history_max:
            self._history = self._history[-self._history_max:]

        logger.info(
            f"Interruption handled: trigger={trigger.value}, "
            f"was_speaking={was_speaking}, cancelled={cancelled_jobs}"
        )

        # Notify callbacks
        for callback in self._callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Interruption callback error: {e}")

        return event

    def add_interrupt_phrase(self, phrase: str):
        """Add a custom interrupt phrase."""
        lower = phrase.lower()
        if lower not in self._interrupt_phrases:
            self._interrupt_phrases.append(lower)
            logger.debug(f"Added interrupt phrase: '{phrase}'")

    def remove_interrupt_phrase(self, phrase: str):
        """Remove an interrupt phrase."""
        lower = phrase.lower()
        if lower in self._interrupt_phrases:
            self._interrupt_phrases.remove(lower)

    def on_interruption(self, callback: Callable[[InterruptionEvent], None]):
        """Register a callback for interruption events."""
        self._callbacks.append(callback)

    def remove_callback(self, callback: Callable):
        """Remove a callback."""
        self._callbacks = [cb for cb in self._callbacks if cb is not callback]

    @property
    def interruption_count(self) -> int:
        return self._interruption_count

    def get_history(self, limit: int = 10) -> list[dict]:
        """Return recent interruption history."""
        return [
            {
                "trigger": e.trigger.value,
                "policy": e.policy.value,
                "timestamp": e.timestamp,
                "reason": e.reason,
                "was_speaking": e.was_speaking,
                "cancelled_jobs": e.cancelled_jobs,
            }
            for e in self._history[-limit:]
        ]

    def get_status(self) -> dict:
        """Return handler status."""
        return {
            "interrupt_phrases_count": len(self._interrupt_phrases),
            "default_policy": self._default_policy.value,
            "interruption_count": self._interruption_count,
            "cooldown_seconds": self._cooldown_seconds,
            "last_interruption": self._last_interruption,
        }
