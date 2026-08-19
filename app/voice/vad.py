"""
VoiceActivityDetector — Energy-based and WebRTC VAD for speech detection.

Determines when a user is speaking vs when there is silence,
enabling efficient audio processing and natural conversation flow.
Supports multiple detection strategies and adaptive thresholds.
"""

from __future__ import annotations

import logging
import time
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

import numpy as np

logger = logging.getLogger("agent.voice.vad")


class VADStrategy(Enum):
    """Voice activity detection strategy."""
    ENERGY = "energy"           # Simple energy threshold
    ZERO_CROSSING = "zcr"      # Zero-crossing rate
    COMBINED = "combined"       # Energy + ZCR combined
    ADAPTIVE = "adaptive"       # Adaptive threshold


class SpeechState(Enum):
    """Current speech detection state."""
    SILENCE = "silence"
    SPEECH_START = "speech_start"
    SPEECH = "speech"
    SPEECH_END = "speech_end"


@dataclass
class VADConfig:
    """Configuration for voice activity detection."""
    strategy: VADStrategy = VADStrategy.COMBINED
    energy_threshold: float = 0.01         # RMS energy threshold (0.0-1.0)
    zcr_threshold: float = 0.1            # Zero-crossing rate threshold
    min_speech_duration_ms: int = 200      # Minimum speech duration in ms
    max_silence_duration_ms: int = 800     # Max silence before speech_end
    pre_speech_buffer_ms: int = 300        # Buffer before speech start
    post_speech_buffer_ms: int = 300       # Buffer after speech end
    sample_rate: int = 16000               # Audio sample rate
    frame_duration_ms: int = 30            # Frame size for analysis
    adaptive_factor: float = 0.05          # How fast adaptive threshold adjusts
    min_energy_threshold: float = 0.002    # Minimum adaptive threshold
    max_energy_threshold: float = 0.1      # Maximum adaptive threshold


@dataclass
class VADResult:
    """Result of voice activity detection on a frame."""
    state: SpeechState
    is_speech: bool
    energy: float
    zcr: float
    confidence: float              # 0.0-1.0 confidence in detection
    timestamp: float = field(default_factory=time.time)


class VoiceActivityDetector:
    """
    Detects voice activity in audio frames.

    Analyzes audio frames to determine if they contain speech or silence.
    Manages speech state transitions (silence → speech_start → speech →
    speech_end → silence) with configurable timing parameters.

    Usage:
        vad = VoiceActivityDetector()

        # Process audio frames
        for frame in audio_frames:
            result = vad.process_frame(frame)
            if result.state == SpeechState.SPEECH_START:
                start_recording()
            elif result.state == SpeechState.SPEECH_END:
                stop_recording()
    """

    def __init__(self, config: Optional[VADConfig] = None):
        self.config = config or VADConfig()

        self._state = SpeechState.SILENCE
        self._speech_start_time: float = 0.0
        self._last_speech_time: float = 0.0
        self._silence_start_time: float = 0.0
        self._adaptive_threshold: float = self.config.energy_threshold
        self._frame_count: int = 0
        self._speech_frame_count: int = 0
        self._total_frames: int = 0
        self._lock = threading.Lock()

        # Circular buffer for noise floor estimation
        self._energy_history: list[float] = []
        self._energy_history_size = 100

        # Frame size in samples
        self._frame_samples = int(
            self.config.sample_rate * self.config.frame_duration_ms / 1000
        )

        logger.info(
            f"VAD initialized: strategy={self.config.strategy.value}, "
            f"energy_threshold={self.config.energy_threshold}"
        )

    def process_frame(self, frame: np.ndarray) -> VADResult:
        """
        Process a single audio frame and return VAD result.

        Args:
            frame: numpy array of audio samples (float32, mono).

        Returns:
            VADResult with current speech state and metrics.
        """
        now = time.time()
        self._total_frames += 1

        # Compute frame features
        energy = self._compute_energy(frame)
        zcr = self._compute_zcr(frame)

        # Determine if frame is speech
        is_speech = self._classify_frame(energy, zcr)

        # Update adaptive threshold
        if self.config.strategy == VADStrategy.ADAPTIVE:
            self._update_adaptive_threshold(energy, is_speech)

        # State machine transitions
        new_state = self._transition(is_speech, now)
        confidence = self._compute_confidence(energy, zcr, is_speech)

        return VADResult(
            state=new_state,
            is_speech=is_speech,
            energy=energy,
            zcr=zcr,
            confidence=confidence,
            timestamp=now,
        )

    def process_chunk(self, audio: np.ndarray) -> list[VADResult]:
        """
        Process a chunk of audio data, splitting into frames.

        Args:
            audio: numpy array of audio samples.

        Returns:
            List of VADResult for each frame in the chunk.
        """
        results = []
        for i in range(0, len(audio) - self._frame_samples + 1, self._frame_samples):
            frame = audio[i:i + self._frame_samples]
            results.append(self.process_frame(frame))
        return results

    def _compute_energy(self, frame: np.ndarray) -> float:
        """Compute RMS energy of an audio frame."""
        if len(frame) == 0:
            return 0.0
        return float(np.sqrt(np.mean(frame.astype(np.float64) ** 2)))

    def _compute_zcr(self, frame: np.ndarray) -> float:
        """Compute zero-crossing rate of an audio frame."""
        if len(frame) < 2:
            return 0.0
        signs = np.sign(frame)
        crossings = np.sum(np.abs(np.diff(signs)) > 0)
        return float(crossings / len(frame))

    def _classify_frame(self, energy: float, zcr: float) -> bool:
        """Classify a frame as speech or silence based on strategy."""
        strategy = self.config.strategy
        threshold = (
            self._adaptive_threshold
            if strategy == VADStrategy.ADAPTIVE
            else self.config.energy_threshold
        )

        if strategy == VADStrategy.ENERGY:
            return energy > threshold

        elif strategy == VADStrategy.ZERO_CROSSING:
            return zcr > self.config.zcr_threshold

        elif strategy in (VADStrategy.COMBINED, VADStrategy.ADAPTIVE):
            energy_pass = energy > threshold
            zcr_pass = zcr > self.config.zcr_threshold * 0.5
            # Combined: energy is primary, ZCR is supporting
            return energy_pass and zcr_pass

        return energy > threshold  # fallback

    def _transition(self, is_speech: bool, now: float) -> SpeechState:
        """Manage state machine transitions."""
        with self._lock:
            if self._state == SpeechState.SILENCE:
                if is_speech:
                    self._speech_start_time = now
                    self._frame_count = 1
                    min_frames = max(1, int(
                        self.config.min_speech_duration_ms /
                        self.config.frame_duration_ms
                    ))
                    if self._frame_count >= min_frames:
                        self._state = SpeechState.SPEECH_START
                        self._last_speech_time = now
                        self._speech_frame_count += 1
                        return SpeechState.SPEECH_START
                    else:
                        # Not enough frames yet, stay in silence
                        return SpeechState.SILENCE

            elif self._state == SpeechState.SPEECH_START:
                if is_speech:
                    self._state = SpeechState.SPEECH
                    self._last_speech_time = now
                    self._speech_frame_count += 1
                    return SpeechState.SPEECH
                else:
                    # False alarm — back to silence
                    self._state = SpeechState.SILENCE
                    self._silence_start_time = now
                    return SpeechState.SILENCE

            elif self._state == SpeechState.SPEECH:
                if is_speech:
                    self._last_speech_time = now
                    self._speech_frame_count += 1
                    return SpeechState.SPEECH
                else:
                    self._silence_start_time = now
                    silence_ms = (now - self._last_speech_time) * 1000
                    if silence_ms >= self.config.max_silence_duration_ms:
                        self._state = SpeechState.SPEECH_END
                        return SpeechState.SPEECH_END
                    else:
                        # Still within allowed silence gap
                        return SpeechState.SPEECH

            elif self._state == SpeechState.SPEECH_END:
                self._state = SpeechState.SILENCE
                self._frame_count = 0
                if is_speech:
                    # New speech immediately after end
                    self._speech_start_time = now
                    self._state = SpeechState.SPEECH_START
                    self._speech_frame_count += 1
                    return SpeechState.SPEECH_START
                return SpeechState.SILENCE

            return self._state

    def _update_adaptive_threshold(self, energy: float, is_speech: bool):
        """Update adaptive threshold based on noise floor estimation."""
        self._energy_history.append(energy)
        if len(self._energy_history) > self._energy_history_size:
            self._energy_history.pop(0)

        if not is_speech and len(self._energy_history) >= 10:
            # Estimate noise floor from recent non-speech frames
            noise_floor = np.median(self._energy_history[-20:])
            target = max(
                self.config.min_energy_threshold,
                min(self.config.max_energy_threshold, noise_floor * 3.0),
            )
            # Smooth adaptation
            self._adaptive_threshold += self.config.adaptive_factor * (
                target - self._adaptive_threshold
            )

    def _compute_confidence(
        self, energy: float, zcr: float, is_speech: bool
    ) -> float:
        """Compute confidence in the speech/silence classification."""
        if not is_speech:
            return 1.0 - min(1.0, energy / max(self.config.energy_threshold, 1e-10))

        # How far above threshold
        ratio = energy / max(self.config.energy_threshold, 1e-10)
        return min(1.0, ratio)

    def reset(self):
        """Reset the VAD state to initial conditions."""
        with self._lock:
            self._state = SpeechState.SILENCE
            self._speech_start_time = 0.0
            self._last_speech_time = 0.0
            self._silence_start_time = 0.0
            self._frame_count = 0
            self._speech_frame_count = 0
            self._energy_history.clear()
            self._adaptive_threshold = self.config.energy_threshold

    @property
    def state(self) -> SpeechState:
        return self._state

    @property
    def speech_ratio(self) -> float:
        """Ratio of speech frames to total frames processed."""
        if self._total_frames == 0:
            return 0.0
        return self._speech_frame_count / self._total_frames

    def get_status(self) -> dict:
        """Return VAD status."""
        return {
            "state": self._state.value,
            "strategy": self.config.strategy.value,
            "energy_threshold": self.config.energy_threshold,
            "adaptive_threshold": self._adaptive_threshold,
            "total_frames": self._total_frames,
            "speech_frames": self._speech_frame_count,
            "speech_ratio": round(self.speech_ratio, 3),
        }
