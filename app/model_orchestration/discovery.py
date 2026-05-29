"""
ModelDiscovery — Automatic detection of local and cloud model runtimes.

Scans the system for:
  - Ollama models (via API)
  - LM Studio models (via API)
  - GGUF files on disk
  - Environment-provided cloud API keys
  - HuggingFace local cache

Produces a unified registry of all available models.
"""

from __future__ import annotations

import os
import logging
from typing import Optional
from datetime import datetime, timezone

from pydantic import BaseModel, Field

logger = logging.getLogger("agent.orchestration.discovery")


class DiscoveredModel(BaseModel):
    """A model discovered on the system."""
    name: str                         # e.g. "qwen3.6"
    provider: str                     # ollama, lmstudio, openai, anthropic, etc.
    runtime: str = "local"            # local or cloud
    size_gb: float = 0.0              # model size in GB
    parameter_count: str = ""         # e.g. "7B", "70B"
    quantization: str = ""            # e.g. "Q4_K_M", "Q8_0", "fp16"
    context_length: int = 4096        # max context window
    family: str = ""                  # qwen, llama, mistral, deepseek, etc.
    tags: list[str] = Field(default_factory=list)
    available: bool = True
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict = Field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.provider}/{self.name}"


class DiscoveryResult(BaseModel):
    """Complete result of a discovery scan."""
    models: list[DiscoveredModel] = Field(default_factory=list)
    local_count: int = 0
    cloud_count: int = 0
    scan_duration_ms: float = 0.0
    errors: list[str] = Field(default_factory=list)


# ─── Family Detection ───────────────────────────────────────

FAMILY_PATTERNS = {
    "qwen": ["qwen", "qwen2", "qwen3"],
    "llama": ["llama", "llama2", "llama3", "codellama"],
    "mistral": ["mistral", "mixtral"],
    "deepseek": ["deepseek"],
    "gemma": ["gemma", "gemma2"],
    "phi": ["phi", "phi3", "phi4"],
    "codestral": ["codestral"],
    "starcoder": ["starcoder"],
    "yi": ["yi"],
    "command-r": ["command-r"],
    "orca": ["orca"],
    "vicuna": ["vicuna"],
    "tinyllama": ["tinyllama"],
    "dolphin": ["dolphin"],
}


def _detect_family(model_name: str) -> str:
    """Detect model family from name."""
    name_lower = model_name.lower()
    for family, patterns in FAMILY_PATTERNS.items():
        for pattern in patterns:
            if pattern in name_lower:
                return family
    return "unknown"


def _parse_param_count(name: str, size_gb: float) -> str:
    """Estimate parameter count from model name or size."""
    name_lower = name.lower()
    # Try to extract from name (e.g., "qwen3.6:35b-a3b")
    import re
    match = re.search(r"(\d+\.?\d*)b", name_lower)
    if match:
        return f"{match.group(1)}B"
    # Estimate from size
    if size_gb > 30:
        return "~70B"
    elif size_gb > 15:
        return "~35B"
    elif size_gb > 7:
        return "~14B"
    elif size_gb > 3:
        return "~7B"
    elif size_gb > 1:
        return "~3B"
    return "unknown"


# ─── Scanners ───────────────────────────────────────────────

def scan_ollama() -> list[DiscoveredModel]:
    """Scan for locally installed Ollama models."""
    models = []
    try:
        import ollama
        result = ollama.list()
        for m in result.get("models", []):
            name = m.get("name", "")
            size_bytes = m.get("size", 0)
            size_gb = round(size_bytes / (1024 ** 3), 1) if size_bytes else 0

            # Parse details
            details = m.get("details", {})
            quant = details.get("quantization_level", "")
            family_raw = details.get("family", "")
            param_size = details.get("parameter_size", "")

            model = DiscoveredModel(
                name=name.split(":")[0] if ":" in name else name,
                provider="ollama",
                runtime="local",
                size_gb=size_gb,
                parameter_count=param_size or _parse_param_count(name, size_gb),
                quantization=quant,
                family=family_raw or _detect_family(name),
                context_length=_estimate_context(name),
                tags=_extract_tags(name),
                available=True,
                metadata={
                    "full_name": name,
                    "digest": m.get("digest", "")[:12],
                    "modified_at": m.get("modified_at", ""),
                },
            )
            models.append(model)
        logger.info(f"Ollama scan: {len(models)} models found")
    except ImportError:
        logger.debug("Ollama package not installed")
    except Exception as e:
        logger.warning(f"Ollama scan failed: {e}")
    return models


def scan_lmstudio() -> list[DiscoveredModel]:
    """Scan LM Studio's local server for loaded models."""
    models = []
    try:
        import requests
        # LM Studio exposes an OpenAI-compatible API on localhost:1234
        resp = requests.get("http://localhost:1234/v1/models", timeout=3)
        if resp.status_code == 200:
            data = resp.json()
            for m in data.get("data", []):
                name = m.get("id", "unknown")
                models.append(DiscoveredModel(
                    name=name,
                    provider="lmstudio",
                    runtime="local",
                    family=_detect_family(name),
                    context_length=_estimate_context(name),
                    tags=_extract_tags(name) + ["lmstudio"],
                    available=True,
                ))
            logger.info(f"LM Studio scan: {len(models)} models found")
    except Exception:
        logger.debug("LM Studio not running or not available")
    return models


def scan_cloud_providers() -> list[DiscoveredModel]:
    """Detect available cloud providers from environment API keys."""
    models = []
    cloud_map = {
        "OPENAI_API_KEY": ("openai", [
            ("gpt-4o", "~200B", 128000),
            ("gpt-4o-mini", "~8B", 128000),
            ("gpt-4-turbo", "~200B", 128000),
        ]),
        "ANTHROPIC_API_KEY": ("anthropic", [
            ("claude-sonnet-4-20250514", "~200B", 200000),
            ("claude-3-haiku", "~20B", 200000),
        ]),
        "GROQ_API_KEY": ("groq", [
            ("llama-3.3-70b-versatile", "70B", 128000),
            ("mixtral-8x7b-32768", "47B", 32768),
            ("gemma2-9b-it", "9B", 8192),
        ]),
        "TOGETHER_API_KEY": ("together", [
            ("meta-llama/Meta-Llama-3.1-70B", "70B", 128000),
        ]),
        "GOOGLE_API_KEY": ("google", [
            ("gemini-2.5-pro", "~200B", 1000000),
            ("gemini-2.5-flash", "~50B", 1000000),
        ]),
        "OPENROUTER_API_KEY": ("openrouter", [
            ("auto", "varies", 128000),
        ]),
    }

    for env_var, (provider, model_list) in cloud_map.items():
        key = os.environ.get(env_var)
        if key:
            for name, params, ctx in model_list:
                models.append(DiscoveredModel(
                    name=name,
                    provider=provider,
                    runtime="cloud",
                    parameter_count=params,
                    context_length=ctx,
                    family=_detect_family(name),
                    tags=["cloud", provider],
                    available=True,
                    metadata={"env_var": env_var},
                ))
            logger.info(f"Cloud provider detected: {provider} ({len(model_list)} models)")

    return models


# ─── Helpers ────────────────────────────────────────────────

def _estimate_context(name: str) -> int:
    """Estimate context length from model name."""
    name_lower = name.lower()
    if "128k" in name_lower or "128000" in name_lower:
        return 128000
    if "32k" in name_lower or "32768" in name_lower:
        return 32768
    if "8k" in name_lower or "8192" in name_lower:
        return 8192
    if any(k in name_lower for k in ["qwen", "llama3", "deepseek"]):
        return 32768
    return 4096


def _extract_tags(name: str) -> list[str]:
    """Extract capability tags from model name."""
    name_lower = name.lower()
    tags = []
    if "code" in name_lower or "coder" in name_lower:
        tags.append("coding")
    if "instruct" in name_lower or "chat" in name_lower:
        tags.append("chat")
    if "vision" in name_lower:
        tags.append("vision")
    if "math" in name_lower:
        tags.append("math")
    if "embed" in name_lower:
        tags.append("embedding")
    return tags


# ─── Main Discovery ────────────────────────────────────────

def discover_all() -> DiscoveryResult:
    """Run all discovery scanners and return unified results."""
    import time
    start = time.time()
    errors = []
    all_models = []

    # Scan local
    try:
        all_models.extend(scan_ollama())
    except Exception as e:
        errors.append(f"ollama: {e}")
    try:
        all_models.extend(scan_lmstudio())
    except Exception as e:
        errors.append(f"lmstudio: {e}")

    # Scan cloud
    try:
        all_models.extend(scan_cloud_providers())
    except Exception as e:
        errors.append(f"cloud: {e}")

    local = sum(1 for m in all_models if m.runtime == "local")
    cloud = sum(1 for m in all_models if m.runtime == "cloud")

    result = DiscoveryResult(
        models=all_models,
        local_count=local,
        cloud_count=cloud,
        scan_duration_ms=(time.time() - start) * 1000,
        errors=errors,
    )
    logger.info(
        f"Discovery complete: {local} local + {cloud} cloud = {len(all_models)} models "
        f"({result.scan_duration_ms:.0f}ms)"
    )
    return result
