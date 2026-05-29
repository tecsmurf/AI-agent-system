"""
FallbackRouter — Smart fallback chains with automatic failover.

When a model fails (crash, timeout, context overflow, API error),
the router automatically reroutes to the next best alternative.

Features:
  - Configurable fallback chains per agent/capability
  - Health tracking (circuit breaker pattern)
  - Failure reason classification
  - Automatic recovery detection
"""

from __future__ import annotations

import time
import logging
from typing import Optional
from collections import defaultdict

from pydantic import BaseModel, Field

logger = logging.getLogger("agent.orchestration.fallback")


class ProviderHealth(BaseModel):
    """Health status for a model provider."""
    model_key: str
    is_healthy: bool = True
    consecutive_failures: int = 0
    last_failure_time: float = 0.0
    last_failure_reason: str = ""
    total_successes: int = 0
    total_failures: int = 0
    avg_latency_ms: float = 0.0
    circuit_open: bool = False  # Circuit breaker: True = provider is disabled

    @property
    def failure_rate(self) -> float:
        total = self.total_successes + self.total_failures
        if total == 0:
            return 0.0
        return self.total_failures / total

    @property
    def health_score(self) -> float:
        """0.0 = dead, 1.0 = perfectly healthy."""
        if self.circuit_open:
            return 0.0
        return max(0.0, 1.0 - self.failure_rate - (self.consecutive_failures * 0.2))


class FallbackChain(BaseModel):
    """An ordered list of model keys to try for a specific purpose."""
    name: str  # e.g. "researcher", "coder", "default"
    chain: list[str] = Field(default_factory=list)  # ordered model keys
    description: str = ""


class FallbackRouter:
    """
    Routes model requests through fallback chains with health tracking.

    Features:
      - Per-model health tracking (success/failure/latency)
      - Circuit breaker pattern (auto-disable failing providers)
      - Named fallback chains for different agent types
      - Auto-recovery after cooldown period
    """

    CIRCUIT_BREAKER_THRESHOLD = 3  # failures before opening circuit
    CIRCUIT_RECOVERY_SECONDS = 60  # seconds before trying again

    def __init__(self):
        self._health: dict[str, ProviderHealth] = {}
        self._chains: dict[str, FallbackChain] = {}
        self._default_chain: list[str] = []

    # ─── Chain Management ───────────────────────────────────

    def set_default_chain(self, chain: list[str]) -> None:
        """Set the default fallback chain."""
        self._default_chain = chain
        logger.info(f"Default fallback: {' → '.join(chain)}")

    def set_chain(self, name: str, chain: list[str], description: str = "") -> None:
        """Set a named fallback chain (e.g., for a specific agent)."""
        self._chains[name] = FallbackChain(name=name, chain=chain, description=description)
        logger.info(f"Fallback chain '{name}': {' → '.join(chain)}")

    def get_chain(self, name: str = "") -> list[str]:
        """Get the fallback chain for a name, or the default."""
        if name and name in self._chains:
            return self._chains[name].chain
        return self._default_chain

    # ─── Health Tracking ────────────────────────────────────

    def _ensure_health(self, key: str) -> ProviderHealth:
        if key not in self._health:
            self._health[key] = ProviderHealth(model_key=key)
        return self._health[key]

    def record_success(self, key: str, latency_ms: float = 0) -> None:
        """Record a successful model call."""
        h = self._ensure_health(key)
        h.is_healthy = True
        h.consecutive_failures = 0
        h.total_successes += 1
        h.circuit_open = False
        # Update rolling average latency
        if h.avg_latency_ms == 0:
            h.avg_latency_ms = latency_ms
        else:
            h.avg_latency_ms = round(h.avg_latency_ms * 0.8 + latency_ms * 0.2, 1)

    def record_failure(self, key: str, reason: str = "") -> None:
        """Record a failed model call."""
        h = self._ensure_health(key)
        h.total_failures += 1
        h.consecutive_failures += 1
        h.last_failure_time = time.time()
        h.last_failure_reason = reason

        # Circuit breaker
        if h.consecutive_failures >= self.CIRCUIT_BREAKER_THRESHOLD:
            h.circuit_open = True
            h.is_healthy = False
            logger.warning(
                f"Circuit opened for {key}: {h.consecutive_failures} consecutive failures"
            )

    def is_healthy(self, key: str) -> bool:
        """Check if a model is healthy (can accept requests)."""
        h = self._ensure_health(key)

        # Check for circuit recovery
        if h.circuit_open:
            elapsed = time.time() - h.last_failure_time
            if elapsed >= self.CIRCUIT_RECOVERY_SECONDS:
                logger.info(f"Circuit half-open for {key}: attempting recovery")
                h.circuit_open = False  # Allow one try
                return True
            return False

        return h.is_healthy

    # ─── Routing ────────────────────────────────────────────

    def get_next_healthy(self, chain_name: str = "") -> Optional[str]:
        """Get the first healthy model from the fallback chain."""
        chain = self.get_chain(chain_name)
        for key in chain:
            if self.is_healthy(key):
                return key
        return None

    def get_ordered_healthy(self, chain_name: str = "") -> list[str]:
        """Get all healthy models from the chain in fallback order."""
        chain = self.get_chain(chain_name)
        return [key for key in chain if self.is_healthy(key)]

    # ─── Info ───────────────────────────────────────────────

    def get_health_report(self) -> list[dict]:
        """Get health status for all tracked providers."""
        return [
            {
                "model": h.model_key,
                "healthy": h.is_healthy,
                "circuit_open": h.circuit_open,
                "success_rate": f"{(1 - h.failure_rate):.0%}",
                "failures": h.total_failures,
                "successes": h.total_successes,
                "avg_latency_ms": round(h.avg_latency_ms, 0),
                "health_score": f"{h.health_score:.0%}",
            }
            for h in self._health.values()
        ]

    def get_chains(self) -> dict:
        """Get all configured fallback chains."""
        result = {"default": self._default_chain}
        for name, chain in self._chains.items():
            result[name] = chain.chain
        return result
