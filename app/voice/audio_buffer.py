"""
AudioBuffer — Thread-safe ring buffer for audio data.

Provides a fixed-capacity circular buffer for audio samples,
supporting concurrent read/write from audio capture and processing threads.
Used between the microphone listener and the VAD/STT pipeline.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

import numpy as np

logger = logging.getLogger("agent.voice.audio_buffer")


class OverflowPolicy(Enum):
    """Policy when buffer is full and new data arrives."""
    DROP_OLDEST = "drop_oldest"   # Overwrite oldest data (ring buffer)
    DROP_NEWEST = "drop_newest"   # Discard incoming data
    BLOCK = "block"               # Block until space is available


@dataclass
class AudioBufferConfig:
    """Configuration for the audio buffer."""
    capacity_seconds: float = 30.0       # Maximum audio duration to store
    sample_rate: int = 16000             # Audio sample rate
    channels: int = 1                    # Number of audio channels
    overflow_policy: OverflowPolicy = OverflowPolicy.DROP_OLDEST
    dtype: str = "float32"               # Numpy dtype for samples


class AudioBuffer:
    """
    Thread-safe ring buffer for audio data.

    Stores audio samples in a fixed-capacity circular buffer,
    allowing concurrent writes (from microphone) and reads
    (from VAD/STT pipeline).

    The buffer supports:
        - Appending audio chunks
        - Reading the last N seconds of audio
        - Draining all buffered audio
        - Frame-based iteration for VAD
        - Capacity monitoring

    Usage:
        buffer = AudioBuffer(capacity_seconds=30.0)

        # Producer thread (microphone)
        buffer.write(audio_chunk)

        # Consumer thread (STT)
        audio = buffer.read_last(seconds=5.0)
        # or
        audio = buffer.drain()
    """

    def __init__(self, config: Optional[AudioBufferConfig] = None):
        self.config = config or AudioBufferConfig()

        self._capacity_samples = int(
            self.config.capacity_seconds * self.config.sample_rate * self.config.channels
        )
        self._buffer = np.zeros(self._capacity_samples, dtype=self.config.dtype)
        self._write_pos: int = 0
        self._read_pos: int = 0
        self._count: int = 0          # Number of valid samples in buffer
        self._total_written: int = 0  # Total samples ever written

        self._lock = threading.Lock()
        self._data_available = threading.Event()
        self._not_full = threading.Event()
        self._not_full.set()

        # Stats
        self._overflow_count: int = 0
        self._underflow_count: int = 0

        logger.debug(
            f"AudioBuffer created: capacity={self.config.capacity_seconds}s "
            f"({self._capacity_samples} samples), "
            f"overflow={self.config.overflow_policy.value}"
        )

    def write(self, data: np.ndarray) -> int:
        """
        Write audio data to the buffer.

        Args:
            data: numpy array of audio samples.

        Returns:
            Number of samples actually written.
        """
        if data.size == 0:
            return 0

        samples = data.flatten().astype(self.config.dtype)
        n = len(samples)

        with self._lock:
            if self.config.overflow_policy == OverflowPolicy.DROP_NEWEST:
                available = self._capacity_samples - self._count
                if available <= 0:
                    self._overflow_count += 1
                    return 0
                n = min(n, available)
                samples = samples[:n]

            elif self.config.overflow_policy == OverflowPolicy.BLOCK:
                # For BLOCK policy, we'd need to release lock and wait
                # For simplicity, fall through to DROP_OLDEST behavior
                pass

            # Write samples into ring buffer
            written = self._write_samples(samples)
            self._total_written += written
            self._data_available.set()

            return written

    def _write_samples(self, samples: np.ndarray) -> int:
        """Write samples into the ring buffer (must hold lock)."""
        n = len(samples)

        if n >= self._capacity_samples:
            # Data larger than buffer — keep only the last capacity_samples
            self._buffer[:] = samples[-self._capacity_samples:]
            self._write_pos = 0
            self._count = self._capacity_samples
            self._overflow_count += 1
            return self._capacity_samples

        # Check if we need to wrap
        end_pos = self._write_pos + n
        if end_pos <= self._capacity_samples:
            self._buffer[self._write_pos:end_pos] = samples
        else:
            # Wrap around
            first_part = self._capacity_samples - self._write_pos
            self._buffer[self._write_pos:] = samples[:first_part]
            remaining = n - first_part
            self._buffer[:remaining] = samples[first_part:]

        # Update positions
        old_count = self._count
        self._write_pos = end_pos % self._capacity_samples
        self._count = min(self._capacity_samples, self._count + n)

        if self._count < old_count + n:
            self._overflow_count += 1
            # Advance read position past overwritten data
            self._read_pos = self._write_pos

        return n

    def read_last(self, seconds: float) -> np.ndarray:
        """
        Read the last N seconds of audio from the buffer.

        Args:
            seconds: Number of seconds of audio to read.

        Returns:
            numpy array of audio samples.
        """
        n_samples = min(
            int(seconds * self.config.sample_rate * self.config.channels),
            self._count,
        )

        if n_samples == 0:
            return np.array([], dtype=self.config.dtype)

        with self._lock:
            return self._read_samples(n_samples)

    def _read_samples(self, n: int) -> np.ndarray:
        """Read n samples from the end of the buffer (must hold lock)."""
        if n > self._count:
            n = self._count

        start = (self._write_pos - n) % self._capacity_samples
        if start + n <= self._capacity_samples:
            return self._buffer[start:start + n].copy()
        else:
            first_part = self._capacity_samples - start
            result = np.empty(n, dtype=self.config.dtype)
            result[:first_part] = self._buffer[start:]
            result[first_part:] = self._buffer[:n - first_part]
            return result

    def drain(self) -> np.ndarray:
        """
        Read and remove all buffered audio.

        Returns:
            numpy array of all buffered audio samples.
        """
        with self._lock:
            if self._count == 0:
                return np.array([], dtype=self.config.dtype)

            data = self._read_samples(self._count)
            self._count = 0
            self._read_pos = self._write_pos
            self._data_available.clear()
            return data

    def peek(self, n_samples: int) -> np.ndarray:
        """Read samples without removing them from the buffer."""
        with self._lock:
            return self._read_samples(min(n_samples, self._count))

    def clear(self):
        """Clear all buffered audio."""
        with self._lock:
            self._count = 0
            self._read_pos = self._write_pos
            self._data_available.clear()

    def wait_for_data(self, timeout: Optional[float] = None) -> bool:
        """
        Block until data is available in the buffer.

        Args:
            timeout: Maximum seconds to wait (None = forever).

        Returns:
            True if data is available, False if timed out.
        """
        return self._data_available.wait(timeout=timeout)

    def iterate_frames(self, frame_duration_ms: int = 30) -> list[np.ndarray]:
        """
        Split buffered audio into fixed-size frames for VAD processing.

        Args:
            frame_duration_ms: Duration of each frame in milliseconds.

        Returns:
            List of numpy arrays, each containing one frame.
        """
        frame_samples = int(
            self.config.sample_rate * frame_duration_ms / 1000
        )

        with self._lock:
            if self._count < frame_samples:
                return []

            audio = self._read_samples(self._count)

        frames = []
        for i in range(0, len(audio) - frame_samples + 1, frame_samples):
            frames.append(audio[i:i + frame_samples])

        return frames

    @property
    def duration_seconds(self) -> float:
        """Current amount of audio in the buffer (seconds)."""
        return self._count / max(1, self.config.sample_rate * self.config.channels)

    @property
    def capacity_seconds(self) -> float:
        """Maximum audio duration the buffer can hold."""
        return self.config.capacity_seconds

    @property
    def fill_ratio(self) -> float:
        """How full the buffer is (0.0 to 1.0)."""
        return self._count / max(1, self._capacity_samples)

    @property
    def is_empty(self) -> bool:
        return self._count == 0

    @property
    def is_full(self) -> bool:
        return self._count >= self._capacity_samples

    @property
    def sample_count(self) -> int:
        return self._count

    def get_status(self) -> dict:
        """Return buffer status."""
        return {
            "capacity_seconds": self.config.capacity_seconds,
            "duration_seconds": round(self.duration_seconds, 2),
            "fill_ratio": round(self.fill_ratio, 3),
            "sample_count": self._count,
            "total_written": self._total_written,
            "overflow_count": self._overflow_count,
            "underflow_count": self._underflow_count,
            "overflow_policy": self.config.overflow_policy.value,
        }
