"""
WakeWordDetector — Keyword-based activation for Jarvis.

Listens for configurable wake phrases ("Jarvis", "Hey Jarvis", etc.)
in transcribed text to switch from passive listening to active command mode.
Supports multiple wake words, fuzzy matching, and cooldown periods.
"""

from __future__ import annotations

import logging
import re
import time
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional

logger = logging.getLogger("agent.voice.wake_word")


class ActivationMode(Enum):
    """How the wake word detector was triggered."""
    WAKE_WORD = "wake_word"
    PUSH_TO_TALK = "push_to_talk"
    MANUAL = "manual"
    API = "api"


@dataclass
class WakeWordConfig:
    """Configuration for wake word detection."""
    wake_words: list[str] = field(default_factory=lambda: [
        "jarvis",
        "hey jarvis",
        "ok jarvis",
        "yo jarvis",
        "hello jarvis",
    ])
    fuzzy_threshold: float = 0.8       # Minimum similarity for fuzzy match
    cooldown_seconds: float = 1.0      # Minimum time between activations
    case_sensitive: bool = False        # Whether matching is case-sensitive
    strip_wake_word: bool = True        # Remove wake word from command text
    require_prefix: bool = False        # Wake word must be at start of utterance


@dataclass
class WakeWordEvent:
    """Event emitted when a wake word is detected."""
    wake_word: str                      # The wake word that matched
    command_text: str                   # Remaining text after wake word
    confidence: float                   # Match confidence (0.0 - 1.0)
    activation_mode: ActivationMode     # How it was triggered
    timestamp: float = field(default_factory=time.time)


class WakeWordDetector:
    """
    Detects wake words in transcribed text to activate Jarvis.

    The detector supports multiple wake phrases and can operate in
    several matching modes:
        - exact: The wake word must appear exactly
        - prefix: The wake word must be at the start of the utterance
        - fuzzy: Allow minor transcription errors

    Usage:
        detector = WakeWordDetector()
        detector.on_wake_word(my_callback)

        # Feed transcribed text
        event = detector.detect("hey jarvis what time is it")
        # event.command_text == "what time is it"
    """

    def __init__(self, config: Optional[WakeWordConfig] = None):
        self.config = config or WakeWordConfig()
        self._callbacks: list[Callable[[WakeWordEvent], None]] = []
        self._last_activation: float = 0.0
        self._is_active = True
        self._activation_count = 0
        self._lock = threading.Lock()

        # Pre-compile patterns for efficient matching
        self._patterns: list[tuple[str, re.Pattern]] = []
        self._compile_patterns()

        logger.info(
            f"WakeWordDetector initialized with {len(self.config.wake_words)} "
            f"wake words: {self.config.wake_words}"
        )

    def _compile_patterns(self):
        """Pre-compile regex patterns for all wake words."""
        self._patterns.clear()
        flags = 0 if self.config.case_sensitive else re.IGNORECASE

        for word in self.config.wake_words:
            escaped = re.escape(word)
            if self.config.require_prefix:
                pattern = re.compile(rf"^{escaped}\b\s*(.*)", flags)
            else:
                pattern = re.compile(rf"\b{escaped}\b\s*(.*)", flags)
            self._patterns.append((word, pattern))

        # Sort by length (longest first) so "hey jarvis" matches before "jarvis"
        self._patterns.sort(key=lambda x: len(x[0]), reverse=True)

    def detect(self, text: str) -> Optional[WakeWordEvent]:
        """
        Check if text contains a wake word.

        Args:
            text: Transcribed text to check.

        Returns:
            WakeWordEvent if wake word detected, None otherwise.
        """
        if not self._is_active or not text:
            return None

        # Check cooldown
        now = time.time()
        with self._lock:
            if now - self._last_activation < self.config.cooldown_seconds:
                return None

        # Try exact/regex matching first
        for wake_word, pattern in self._patterns:
            match = pattern.search(text)
            if match:
                command_text = match.group(1).strip() if match.lastindex else ""
                if not self.config.strip_wake_word:
                    command_text = text

                event = WakeWordEvent(
                    wake_word=wake_word,
                    command_text=command_text,
                    confidence=1.0,
                    activation_mode=ActivationMode.WAKE_WORD,
                )
                self._record_activation(event)
                return event

        # Try fuzzy matching if enabled
        if self.config.fuzzy_threshold < 1.0:
            event = self._fuzzy_detect(text)
            if event:
                self._record_activation(event)
                return event

        return None

    def _fuzzy_detect(self, text: str) -> Optional[WakeWordEvent]:
        """Attempt fuzzy matching against wake words."""
        text_lower = text.lower() if not self.config.case_sensitive else text
        text_words = text_lower.split()

        for wake_word in self.config.wake_words:
            ww_lower = wake_word.lower() if not self.config.case_sensitive else wake_word
            ww_words = ww_lower.split()
            ww_len = len(ww_words)

            # Slide wake word over text words
            for i in range(len(text_words) - ww_len + 1):
                candidate = " ".join(text_words[i:i + ww_len])
                similarity = self._string_similarity(ww_lower, candidate)

                if similarity >= self.config.fuzzy_threshold:
                    # Extract command text (everything after the matched segment)
                    remaining_words = text_words[i + ww_len:]
                    command_text = " ".join(remaining_words).strip()

                    return WakeWordEvent(
                        wake_word=wake_word,
                        command_text=command_text,
                        confidence=similarity,
                        activation_mode=ActivationMode.WAKE_WORD,
                    )

        return None

    @staticmethod
    def _string_similarity(a: str, b: str) -> float:
        """
        Compute normalized similarity between two strings.

        Uses a simple character-level approach suitable for short wake words.
        Returns a value between 0.0 (completely different) and 1.0 (identical).
        """
        if a == b:
            return 1.0
        if not a or not b:
            return 0.0

        # Levenshtein-based similarity
        len_a, len_b = len(a), len(b)
        if abs(len_a - len_b) > max(len_a, len_b) * 0.4:
            return 0.0  # Too different in length

        # Simple edit distance (optimized for short strings)
        matrix = list(range(len_b + 1))
        for i in range(1, len_a + 1):
            prev = matrix[0]
            matrix[0] = i
            for j in range(1, len_b + 1):
                temp = matrix[j]
                if a[i - 1] == b[j - 1]:
                    matrix[j] = prev
                else:
                    matrix[j] = 1 + min(prev, matrix[j], matrix[j - 1])
                prev = temp

        distance = matrix[len_b]
        max_len = max(len_a, len_b)
        return 1.0 - (distance / max_len)

    def _record_activation(self, event: WakeWordEvent):
        """Record an activation and notify callbacks."""
        with self._lock:
            self._last_activation = event.timestamp
            self._activation_count += 1

        logger.info(
            f"Wake word detected: '{event.wake_word}' "
            f"(confidence={event.confidence:.2f}, "
            f"command='{event.command_text[:50]}')"
        )

        # Notify callbacks
        for callback in self._callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Wake word callback error: {e}")

    def on_wake_word(self, callback: Callable[[WakeWordEvent], None]):
        """Register a callback for wake word detection."""
        self._callbacks.append(callback)

    def remove_callback(self, callback: Callable):
        """Remove a previously registered callback."""
        self._callbacks = [cb for cb in self._callbacks if cb is not callback]

    def add_wake_word(self, word: str):
        """Add a new wake word at runtime."""
        if word not in self.config.wake_words:
            self.config.wake_words.append(word)
            self._compile_patterns()
            logger.info(f"Added wake word: '{word}'")

    def remove_wake_word(self, word: str):
        """Remove a wake word at runtime."""
        if word in self.config.wake_words:
            self.config.wake_words.remove(word)
            self._compile_patterns()
            logger.info(f"Removed wake word: '{word}'")

    def set_active(self, active: bool):
        """Enable or disable wake word detection."""
        self._is_active = active
        logger.info(f"Wake word detection {'enabled' if active else 'disabled'}")

    @property
    def is_active(self) -> bool:
        return self._is_active

    @property
    def activation_count(self) -> int:
        return self._activation_count

    def get_status(self) -> dict:
        """Return detector status."""
        return {
            "is_active": self._is_active,
            "wake_words": self.config.wake_words,
            "activation_count": self._activation_count,
            "fuzzy_threshold": self.config.fuzzy_threshold,
            "cooldown_seconds": self.config.cooldown_seconds,
            "last_activation": self._last_activation,
        }
