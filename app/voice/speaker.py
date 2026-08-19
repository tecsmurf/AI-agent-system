"""
Speaker — Local text-to-speech using pyttsx3.

Queue-based TTS that speaks responses without blocking the main thread.
Supports voice selection, speed/volume control, and interruption.
"""

from __future__ import annotations

import logging
import queue
import threading
from typing import Optional

logger = logging.getLogger("agent.voice.speaker")


class VoiceSpeaker:
    """
    Text-to-speech using pyttsx3 (OS-native speech engine).

    On Windows, uses SAPI5. On macOS, uses NSSpeechSynthesizer.
    On Linux, uses espeak.

    Runs in a background thread to avoid blocking the UI/agent.
    """

    def __init__(
        self,
        rate: int = 175,
        volume: float = 0.9,
        voice_index: int = 0,
    ):
        self.rate = rate
        self.volume = volume
        self.voice_index = voice_index

        self._engine = None
        self._queue: queue.Queue[Optional[str]] = queue.Queue()
        self._thread: Optional[threading.Thread] = None
        self._is_speaking = False
        self._is_running = False
        self._lock = threading.Lock()
        self._available_voices: list[dict] = []

    def _ensure_engine(self):
        """Initialize pyttsx3 engine (must be called from the speaker thread)."""
        if self._engine is not None:
            return

        try:
            import pyttsx3
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", self.rate)
            self._engine.setProperty("volume", self.volume)

            # Get available voices
            voices = self._engine.getProperty("voices")
            self._available_voices = [
                {
                    "id": v.id,
                    "name": v.name,
                    "languages": getattr(v, "languages", []),
                    "gender": getattr(v, "gender", "unknown"),
                }
                for v in voices
            ]

            # Set voice
            if voices and self.voice_index < len(voices):
                self._engine.setProperty("voice", voices[self.voice_index].id)

            logger.info(
                f"TTS engine initialized: {len(voices)} voices available, "
                f"rate={self.rate}, volume={self.volume}"
            )

        except ImportError:
            raise ImportError(
                "pyttsx3 is required for voice output. "
                "Install it with: pip install pyttsx3"
            )

    def start(self):
        """Start the speaker background thread."""
        if self._is_running:
            return

        self._is_running = True
        self._thread = threading.Thread(target=self._speaker_loop, daemon=True)
        self._thread.start()
        logger.info("Speaker started")

    def stop(self):
        """Stop the speaker and clear the queue."""
        self._is_running = False
        self._queue.put(None)  # Sentinel to unblock the thread
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("Speaker stopped")

    def speak(self, text: str):
        """
        Queue text to be spoken.

        Splits long text into sentences for natural pauses.
        """
        if not text or not text.strip():
            return

        # Split into sentences for natural delivery
        sentences = self._split_sentences(text)
        for sentence in sentences:
            if sentence.strip():
                self._queue.put(sentence.strip())

    def interrupt(self):
        """Stop current speech and clear the queue."""
        # Clear the queue
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

        # Stop current speech
        if self._engine and self._is_speaking:
            try:
                self._engine.stop()
            except Exception:
                pass
        self._is_speaking = False

    def _speaker_loop(self):
        """Background loop that processes the speech queue."""
        self._ensure_engine()

        while self._is_running:
            try:
                text = self._queue.get(timeout=1.0)
                if text is None:
                    break

                self._is_speaking = True
                logger.debug(f"Speaking: '{text[:50]}...'")

                try:
                    self._engine.say(text)
                    self._engine.runAndWait()
                except Exception as e:
                    logger.error(f"Speech failed: {e}")

                self._is_speaking = False

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Speaker loop error: {e}")
                self._is_speaking = False

    @staticmethod
    def _split_sentences(text: str) -> list[str]:
        """Split text into sentences for natural speech delivery."""
        import re
        # Split on sentence-ending punctuation
        sentences = re.split(r'(?<=[.!?])\s+', text)
        # Also split very long segments at commas
        result = []
        for s in sentences:
            if len(s) > 200:
                parts = s.split(", ")
                current = ""
                for part in parts:
                    if len(current) + len(part) > 150:
                        if current:
                            result.append(current.strip())
                        current = part
                    else:
                        current = current + ", " + part if current else part
                if current:
                    result.append(current.strip())
            else:
                result.append(s)
        return result

    def set_rate(self, rate: int):
        """Change speech rate."""
        self.rate = rate
        if self._engine:
            self._engine.setProperty("rate", rate)

    def set_volume(self, volume: float):
        """Change speech volume."""
        self.volume = max(0.0, min(1.0, volume))
        if self._engine:
            self._engine.setProperty("volume", self.volume)

    def set_voice(self, index: int):
        """Switch to a different voice by index."""
        self.voice_index = index
        if self._engine and self._available_voices:
            if index < len(self._available_voices):
                self._engine.setProperty(
                    "voice", self._available_voices[index]["id"]
                )

    @property
    def is_speaking(self) -> bool:
        return self._is_speaking

    def get_status(self) -> dict:
        """Return speaker status."""
        return {
            "is_speaking": self._is_speaking,
            "is_running": self._is_running,
            "rate": self.rate,
            "volume": self.volume,
            "voice_index": self.voice_index,
            "available_voices": len(self._available_voices),
            "queue_size": self._queue.qsize(),
        }

    def list_voices(self) -> list[dict]:
        """Return available voice options."""
        return self._available_voices

    def cancel(self):
        """
        Cancel current speech — alias for interrupt().

        Provided for compatibility with InterruptionHandler which
        calls cancel() on the speaker.
        """
        self.interrupt()

    @property
    def is_idle(self) -> bool:
        """Whether the speaker is idle (not speaking and empty queue)."""
        return not self._is_speaking and self._queue.empty()
