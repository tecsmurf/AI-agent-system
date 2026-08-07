"""
Listener — Microphone capture with voice activity detection.

Captures audio from the microphone when voice is detected,
using energy-based voice activity detection (VAD).
Supports push-to-talk, continuous listening, and wake word modes.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Optional

import numpy as np

logger = logging.getLogger("agent.voice.listener")


class MicrophoneListener:
    """
    Captures audio from the microphone with voice activity detection.

    Modes:
        - push_to_talk: Records while explicitly triggered
        - continuous: Records whenever voice energy exceeds threshold
        - wake_word: Listens for a wake phrase before capturing command
    """

    def __init__(
        self,
        silence_threshold: int = 500,
        record_seconds: float = 5.0,
        sample_rate: int = 16000,
        channels: int = 1,
        mode: str = "push_to_talk",
        wake_word: str = "hey agent",
    ):
        self.silence_threshold = silence_threshold
        self.record_seconds = record_seconds
        self.sample_rate = sample_rate
        self.channels = channels
        self.mode = mode
        self.wake_word = wake_word.lower()

        self._is_listening = False
        self._is_recording = False
        self._lock = threading.Lock()
        self._on_audio_captured: Optional[Callable] = None
        self._stream = None
        self._sd = None

    def _ensure_sounddevice(self):
        """Lazy import sounddevice to avoid startup errors if not installed."""
        if self._sd is None:
            try:
                import sounddevice as sd
                self._sd = sd
            except ImportError:
                raise ImportError(
                    "sounddevice is required for voice input. "
                    "Install it with: pip install sounddevice"
                )
        return self._sd

    def start_listening(self, on_audio_captured: Callable[[np.ndarray], None]):
        """
        Start listening for audio in a background thread.

        Args:
            on_audio_captured: Callback invoked with a numpy audio array
                when a voice segment is captured.
        """
        self._on_audio_captured = on_audio_captured
        self._is_listening = True

        if self.mode == "continuous":
            thread = threading.Thread(target=self._continuous_loop, daemon=True)
            thread.start()
            logger.info("Continuous listening started")
        else:
            logger.info(f"Listener ready in {self.mode} mode")

    def stop_listening(self):
        """Stop listening for audio."""
        self._is_listening = False
        self._is_recording = False
        logger.info("Listener stopped")

    def capture_once(self) -> Optional[np.ndarray]:
        """
        Record a single utterance (push-to-talk mode).

        Returns:
            numpy array of audio data, or None if capture failed.
        """
        sd = self._ensure_sounddevice()

        try:
            logger.debug(f"Recording for {self.record_seconds}s...")
            self._is_recording = True

            # Record audio
            frames = int(self.sample_rate * self.record_seconds)
            audio = sd.rec(
                frames,
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype="float32",
            )
            sd.wait()
            self._is_recording = False

            # Check if audio has enough energy (not just silence)
            energy = np.sqrt(np.mean(audio ** 2))
            if energy < self.silence_threshold / 32768:
                logger.debug(f"Audio too quiet (energy={energy:.4f}), discarding")
                return None

            logger.debug(f"Captured audio: {len(audio)} samples, energy={energy:.4f}")
            return audio.flatten()

        except Exception as e:
            self._is_recording = False
            logger.error(f"Audio capture failed: {e}")
            return None

    def _continuous_loop(self):
        """Background loop for continuous listening mode."""
        sd = self._ensure_sounddevice()
        chunk_duration = 0.5  # seconds per chunk
        chunk_frames = int(self.sample_rate * chunk_duration)
        silence_chunks = 0
        max_silence_chunks = 4  # 2 seconds of silence = end of utterance
        audio_buffer = []

        while self._is_listening:
            try:
                # Record a small chunk
                chunk = sd.rec(
                    chunk_frames,
                    samplerate=self.sample_rate,
                    channels=self.channels,
                    dtype="float32",
                )
                sd.wait()

                energy = np.sqrt(np.mean(chunk ** 2))

                if energy > self.silence_threshold / 32768:
                    # Voice detected
                    audio_buffer.append(chunk.flatten())
                    silence_chunks = 0
                    self._is_recording = True
                elif self._is_recording:
                    # Silence after voice
                    silence_chunks += 1
                    audio_buffer.append(chunk.flatten())

                    if silence_chunks >= max_silence_chunks:
                        # End of utterance
                        full_audio = np.concatenate(audio_buffer)
                        audio_buffer = []
                        silence_chunks = 0
                        self._is_recording = False

                        if self._on_audio_captured:
                            self._on_audio_captured(full_audio)

                # Prevent buffer from growing too large
                max_chunks = int(self.record_seconds / chunk_duration) * 2
                if len(audio_buffer) > max_chunks:
                    full_audio = np.concatenate(audio_buffer)
                    audio_buffer = []
                    self._is_recording = False
                    if self._on_audio_captured:
                        self._on_audio_captured(full_audio)

            except Exception as e:
                logger.error(f"Continuous listening error: {e}")
                time.sleep(0.5)

    @property
    def is_listening(self) -> bool:
        return self._is_listening

    @property
    def is_recording(self) -> bool:
        return self._is_recording

    def get_status(self) -> dict:
        """Return listener status."""
        return {
            "is_listening": self._is_listening,
            "is_recording": self._is_recording,
            "mode": self.mode,
            "sample_rate": self.sample_rate,
            "silence_threshold": self.silence_threshold,
        }
