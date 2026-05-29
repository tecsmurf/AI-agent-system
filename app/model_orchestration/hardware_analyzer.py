"""
HardwareAnalyzer — Detects system hardware for model allocation decisions.

Scans:
  - GPU name, VRAM
  - System RAM
  - CPU cores and usage
  - Available accelerators

Produces hardware-aware recommendations for which models
can run locally vs. should be routed to cloud.
"""

from __future__ import annotations

import os
import platform
import logging
from typing import Optional

from pydantic import BaseModel, Field

logger = logging.getLogger("agent.orchestration.hardware")


class HardwareProfile(BaseModel):
    """System hardware profile."""
    # CPU
    cpu_name: str = ""
    cpu_cores: int = 0
    cpu_threads: int = 0

    # Memory
    ram_total_gb: float = 0.0
    ram_available_gb: float = 0.0

    # GPU
    gpu_available: bool = False
    gpu_name: str = ""
    gpu_vram_gb: float = 0.0
    gpu_vram_free_gb: float = 0.0
    gpu_driver: str = ""
    cuda_available: bool = False

    # Platform
    os_name: str = ""
    os_version: str = ""
    python_version: str = ""

    # Recommendations
    max_local_model_gb: float = 0.0
    recommended_quantization: str = ""

    def can_run_locally(self, model_size_gb: float) -> bool:
        """Check if a model of the given size can run locally."""
        if model_size_gb <= 0:
            return True
        return model_size_gb <= self.max_local_model_gb


class HardwareAnalyzer:
    """
    Analyzes system hardware and recommends model allocation.

    Detects:
      - CPU, RAM, GPU via psutil and platform APIs
      - CUDA/VRAM via nvidia-smi or torch if available
      - Provides model size limits and quantization recommendations
    """

    def __init__(self):
        self._profile: Optional[HardwareProfile] = None

    def analyze(self) -> HardwareProfile:
        """Run a full hardware analysis."""
        profile = HardwareProfile(
            os_name=platform.system(),
            os_version=platform.version(),
            python_version=platform.python_version(),
        )

        # CPU
        profile.cpu_cores = os.cpu_count() or 1
        profile.cpu_threads = profile.cpu_cores
        try:
            profile.cpu_name = platform.processor() or "Unknown CPU"
        except Exception:
            profile.cpu_name = "Unknown CPU"

        # RAM via psutil
        self._detect_ram(profile)

        # GPU via multiple methods
        self._detect_gpu(profile)

        # Compute recommendations
        self._compute_recommendations(profile)

        self._profile = profile
        logger.info(
            f"Hardware: {profile.cpu_cores} cores, "
            f"{profile.ram_total_gb:.1f}GB RAM, "
            f"GPU={'Yes (' + profile.gpu_name + ')' if profile.gpu_available else 'No'}, "
            f"max_local={profile.max_local_model_gb:.1f}GB"
        )
        return profile

    @property
    def profile(self) -> HardwareProfile:
        if self._profile is None:
            return self.analyze()
        return self._profile

    def _detect_ram(self, profile: HardwareProfile) -> None:
        """Detect system RAM."""
        try:
            import psutil
            mem = psutil.virtual_memory()
            profile.ram_total_gb = round(mem.total / (1024 ** 3), 1)
            profile.ram_available_gb = round(mem.available / (1024 ** 3), 1)
        except ImportError:
            # Fallback: read from OS
            try:
                if platform.system() == "Windows":
                    import ctypes
                    kernel32 = ctypes.windll.kernel32
                    mem_status = ctypes.c_ulonglong()
                    kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(mem_status))
                    profile.ram_total_gb = round(mem_status.value / (1024 ** 2), 1)
                    profile.ram_available_gb = profile.ram_total_gb * 0.6  # estimate
            except Exception:
                profile.ram_total_gb = 8.0  # conservative default
                profile.ram_available_gb = 4.0

    def _detect_gpu(self, profile: HardwareProfile) -> None:
        """Detect GPU and VRAM."""
        # Method 1: torch.cuda
        try:
            import torch
            if torch.cuda.is_available():
                profile.gpu_available = True
                profile.cuda_available = True
                profile.gpu_name = torch.cuda.get_device_name(0)
                total = torch.cuda.get_device_properties(0).total_mem
                profile.gpu_vram_gb = round(total / (1024 ** 3), 1)
                profile.gpu_vram_free_gb = round(
                    (total - torch.cuda.memory_allocated(0)) / (1024 ** 3), 1
                )
                return
        except ImportError:
            pass

        # Method 2: nvidia-smi
        try:
            import subprocess
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total,memory.free,driver_version",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=5,
            )
            if result.returncode == 0:
                parts = result.stdout.strip().split(",")
                if len(parts) >= 3:
                    profile.gpu_available = True
                    profile.gpu_name = parts[0].strip()
                    profile.gpu_vram_gb = round(float(parts[1].strip()) / 1024, 1)
                    profile.gpu_vram_free_gb = round(float(parts[2].strip()) / 1024, 1)
                    profile.gpu_driver = parts[3].strip() if len(parts) > 3 else ""
                    profile.cuda_available = True
                    return
        except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
            pass

        # No GPU detected
        profile.gpu_available = False
        logger.debug("No GPU detected")

    def _compute_recommendations(self, profile: HardwareProfile) -> None:
        """Compute model size limits and quantization recommendations."""
        if profile.gpu_available and profile.gpu_vram_gb > 0:
            # GPU inference: model must fit in ~80% of VRAM
            profile.max_local_model_gb = round(profile.gpu_vram_gb * 0.8, 1)

            if profile.gpu_vram_gb >= 24:
                profile.recommended_quantization = "Q8_0 or fp16"
            elif profile.gpu_vram_gb >= 12:
                profile.recommended_quantization = "Q4_K_M or Q5_K_M"
            elif profile.gpu_vram_gb >= 8:
                profile.recommended_quantization = "Q4_K_M"
            else:
                profile.recommended_quantization = "Q3_K_M or Q4_0"
        else:
            # CPU-only: limited by RAM, much slower
            profile.max_local_model_gb = round(profile.ram_available_gb * 0.5, 1)
            profile.recommended_quantization = "Q4_0 (CPU)"

    def get_allocation_advice(self, model_size_gb: float) -> dict:
        """Get allocation advice for a specific model size."""
        p = self.profile
        can_local = p.can_run_locally(model_size_gb)

        return {
            "can_run_locally": can_local,
            "recommended_runtime": "local" if can_local else "cloud",
            "gpu_available": p.gpu_available,
            "vram_headroom_gb": round(p.gpu_vram_gb - model_size_gb, 1) if p.gpu_available else 0,
            "ram_headroom_gb": round(p.ram_available_gb - model_size_gb, 1),
            "recommended_quantization": p.recommended_quantization,
        }
