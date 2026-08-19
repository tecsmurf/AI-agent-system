"""
AudioDeviceManager — Enumerate, select, and diagnose audio devices.

Provides discovery and management of microphone and speaker devices,
allowing the user to choose specific input/output devices and run
diagnostic tests to verify audio hardware is working correctly.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger("agent.voice.devices")


class DeviceType(Enum):
    """Type of audio device."""
    INPUT = "input"       # Microphone
    OUTPUT = "output"     # Speaker/Headphone
    DUPLEX = "duplex"     # Both input and output


class DeviceStatus(Enum):
    """Status of an audio device."""
    AVAILABLE = "available"
    BUSY = "busy"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"


@dataclass
class AudioDevice:
    """Represents an audio device."""
    index: int                          # Device index in sounddevice
    name: str                           # Human-readable name
    device_type: DeviceType             # Input/Output/Duplex
    max_input_channels: int = 0         # Max recording channels
    max_output_channels: int = 0        # Max playback channels
    default_sample_rate: float = 44100  # Default sample rate
    is_default: bool = False            # System default device
    status: DeviceStatus = DeviceStatus.UNKNOWN
    host_api: str = ""                  # Host API name (WASAPI, ALSA, etc.)

    @property
    def is_input(self) -> bool:
        return self.max_input_channels > 0

    @property
    def is_output(self) -> bool:
        return self.max_output_channels > 0


@dataclass
class DiagnosticResult:
    """Result of an audio device diagnostic test."""
    device: AudioDevice
    test_name: str
    success: bool
    message: str
    latency_ms: Optional[float] = None
    sample_rate: Optional[float] = None
    error: Optional[str] = None


class AudioDeviceManager:
    """
    Manages audio input/output devices.

    Provides device enumeration, selection, and diagnostic testing.
    Lazy-loads sounddevice to avoid import errors on systems without
    audio support.

    Usage:
        manager = AudioDeviceManager()
        devices = manager.list_devices()

        # Select devices
        manager.set_input_device(0)
        manager.set_output_device(1)

        # Run diagnostics
        results = manager.run_diagnostics()
    """

    def __init__(self):
        self._sd = None
        self._devices: list[AudioDevice] = []
        self._selected_input: Optional[int] = None
        self._selected_output: Optional[int] = None
        self._lock = threading.Lock()
        self._last_scan_time: float = 0.0

    def _ensure_sounddevice(self):
        """Lazy import sounddevice."""
        if self._sd is None:
            try:
                import sounddevice as sd
                self._sd = sd
            except ImportError:
                logger.warning("sounddevice not installed — audio device management unavailable")
                return None
        return self._sd

    def scan_devices(self) -> list[AudioDevice]:
        """
        Scan and enumerate all available audio devices.

        Returns:
            List of AudioDevice objects.
        """
        sd = self._ensure_sounddevice()
        if sd is None:
            return []

        import time
        self._last_scan_time = time.time()

        try:
            devices_info = sd.query_devices()
            default_input = sd.default.device[0]
            default_output = sd.default.device[1]
            host_apis = sd.query_hostapis()

            self._devices.clear()

            for i, info in enumerate(devices_info):
                max_in = info.get("max_input_channels", 0)
                max_out = info.get("max_output_channels", 0)

                if max_in > 0 and max_out > 0:
                    dtype = DeviceType.DUPLEX
                elif max_in > 0:
                    dtype = DeviceType.INPUT
                elif max_out > 0:
                    dtype = DeviceType.OUTPUT
                else:
                    continue  # Skip devices with no channels

                api_index = info.get("hostapi", 0)
                api_name = (
                    host_apis[api_index]["name"]
                    if api_index < len(host_apis)
                    else "Unknown"
                )

                device = AudioDevice(
                    index=i,
                    name=info["name"],
                    device_type=dtype,
                    max_input_channels=max_in,
                    max_output_channels=max_out,
                    default_sample_rate=info.get("default_samplerate", 44100),
                    is_default=(i == default_input or i == default_output),
                    status=DeviceStatus.AVAILABLE,
                    host_api=api_name,
                )
                self._devices.append(device)

            logger.info(f"Scanned {len(self._devices)} audio devices")
            return self._devices

        except Exception as e:
            logger.error(f"Device scan failed: {e}")
            return []

    def list_devices(self, device_type: Optional[DeviceType] = None) -> list[AudioDevice]:
        """
        List available audio devices, optionally filtered by type.

        Args:
            device_type: Filter by INPUT, OUTPUT, or DUPLEX. None = all.

        Returns:
            List of matching AudioDevice objects.
        """
        if not self._devices:
            self.scan_devices()

        if device_type is None:
            return list(self._devices)

        return [
            d for d in self._devices
            if d.device_type == device_type
            or (device_type == DeviceType.INPUT and d.is_input)
            or (device_type == DeviceType.OUTPUT and d.is_output)
        ]

    def list_inputs(self) -> list[AudioDevice]:
        """List available input (microphone) devices."""
        return [d for d in self.list_devices() if d.is_input]

    def list_outputs(self) -> list[AudioDevice]:
        """List available output (speaker) devices."""
        return [d for d in self.list_devices() if d.is_output]

    def get_device(self, index: int) -> Optional[AudioDevice]:
        """Get a specific device by index."""
        for d in self._devices:
            if d.index == index:
                return d
        return None

    def set_input_device(self, index: int) -> bool:
        """
        Set the active input (microphone) device.

        Args:
            index: Device index.

        Returns:
            True if device was set successfully.
        """
        device = self.get_device(index)
        if device is None or not device.is_input:
            logger.error(f"Device {index} is not a valid input device")
            return False

        sd = self._ensure_sounddevice()
        if sd:
            sd.default.device = (index, sd.default.device[1])
            self._selected_input = index
            logger.info(f"Input device set to: [{index}] {device.name}")
            return True
        return False

    def set_output_device(self, index: int) -> bool:
        """
        Set the active output (speaker) device.

        Args:
            index: Device index.

        Returns:
            True if device was set successfully.
        """
        device = self.get_device(index)
        if device is None or not device.is_output:
            logger.error(f"Device {index} is not a valid output device")
            return False

        sd = self._ensure_sounddevice()
        if sd:
            sd.default.device = (sd.default.device[0], index)
            self._selected_output = index
            logger.info(f"Output device set to: [{index}] {device.name}")
            return True
        return False

    def get_default_input(self) -> Optional[AudioDevice]:
        """Get the system default input device."""
        for d in self._devices:
            if d.is_default and d.is_input:
                return d
        return None

    def get_default_output(self) -> Optional[AudioDevice]:
        """Get the system default output device."""
        for d in self._devices:
            if d.is_default and d.is_output:
                return d
        return None

    def test_input(self, device_index: Optional[int] = None, duration: float = 1.0) -> DiagnosticResult:
        """
        Test an input device by recording a short audio sample.

        Args:
            device_index: Device to test (None = default).
            duration: Test recording duration in seconds.

        Returns:
            DiagnosticResult with test outcome.
        """
        sd = self._ensure_sounddevice()
        device = self.get_device(device_index) if device_index is not None else self.get_default_input()

        if not device:
            return DiagnosticResult(
                device=AudioDevice(index=-1, name="unknown", device_type=DeviceType.INPUT),
                test_name="input_test",
                success=False,
                message="No input device found",
            )

        if sd is None:
            return DiagnosticResult(
                device=device,
                test_name="input_test",
                success=False,
                message="sounddevice not installed",
            )

        try:
            import time
            import numpy as np

            start = time.time()
            audio = sd.rec(
                int(device.default_sample_rate * duration),
                samplerate=int(device.default_sample_rate),
                channels=1,
                dtype="float32",
                device=device.index,
            )
            sd.wait()
            elapsed = (time.time() - start) * 1000

            energy = float(np.sqrt(np.mean(audio ** 2)))

            return DiagnosticResult(
                device=device,
                test_name="input_test",
                success=True,
                message=f"Recording OK (energy={energy:.4f})",
                latency_ms=round(elapsed, 1),
                sample_rate=device.default_sample_rate,
            )

        except Exception as e:
            return DiagnosticResult(
                device=device,
                test_name="input_test",
                success=False,
                message=f"Recording failed: {e}",
                error=str(e),
            )

    def test_output(self, device_index: Optional[int] = None, duration: float = 0.5) -> DiagnosticResult:
        """
        Test an output device by playing a short tone.

        Args:
            device_index: Device to test (None = default).
            duration: Test tone duration in seconds.

        Returns:
            DiagnosticResult with test outcome.
        """
        sd = self._ensure_sounddevice()
        device = self.get_device(device_index) if device_index is not None else self.get_default_output()

        if not device:
            return DiagnosticResult(
                device=AudioDevice(index=-1, name="unknown", device_type=DeviceType.OUTPUT),
                test_name="output_test",
                success=False,
                message="No output device found",
            )

        if sd is None:
            return DiagnosticResult(
                device=device,
                test_name="output_test",
                success=False,
                message="sounddevice not installed",
            )

        try:
            import numpy as np

            sample_rate = int(device.default_sample_rate)
            t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
            tone = 0.3 * np.sin(2 * np.pi * 440 * t).astype("float32")

            sd.play(tone, samplerate=sample_rate, device=device.index)
            sd.wait()

            return DiagnosticResult(
                device=device,
                test_name="output_test",
                success=True,
                message="Playback OK (440Hz tone)",
                sample_rate=device.default_sample_rate,
            )

        except Exception as e:
            return DiagnosticResult(
                device=device,
                test_name="output_test",
                success=False,
                message=f"Playback failed: {e}",
                error=str(e),
            )

    def run_diagnostics(self) -> list[DiagnosticResult]:
        """Run diagnostic tests on default input and output devices."""
        results = []
        results.append(self.test_input())
        results.append(self.test_output())
        return results

    def get_status(self) -> dict:
        """Return device manager status."""
        return {
            "total_devices": len(self._devices),
            "input_devices": len(self.list_inputs()),
            "output_devices": len(self.list_outputs()),
            "selected_input": self._selected_input,
            "selected_output": self._selected_output,
            "last_scan": self._last_scan_time,
        }
