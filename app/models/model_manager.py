"""
ModelManager — Universal multi-model management system.

Handles provider registration, model switching, fallback chains,
and provides a single unified interface for all LLM interactions.
"""

from __future__ import annotations

import logging
from typing import Generator, Optional

from app.models.base import BaseModelProvider, ModelConfig, ModelResponse

logger = logging.getLogger("agent.models.manager")


class ModelManager:
    """
    Central manager for all LLM providers.

    Supports:
      - Multiple provider registration
      - Active model switching
      - Fallback chains (if primary fails, try secondary)
      - Unified chat/stream interface
    """

    def __init__(self):
        self._providers: dict[str, BaseModelProvider] = {}
        self._active_key: Optional[str] = None
        self._fallback_chain: list[str] = []

    @staticmethod
    def _make_key(provider: str, model: str) -> str:
        return f"{provider}/{model}"

    def register(self, provider: BaseModelProvider) -> None:
        """Register a model provider."""
        key = self._make_key(provider.config.provider, provider.config.model_name)
        self._providers[key] = provider
        if self._active_key is None:
            self._active_key = key
        logger.info(f"Registered model provider: {key}")

    def set_active(self, provider: str, model: str) -> None:
        """Set the active model provider."""
        key = self._make_key(provider, model)
        if key not in self._providers:
            raise ValueError(f"Provider '{key}' not registered")
        self._active_key = key
        logger.info(f"Active model set to: {key}")

    def set_fallback_chain(self, chain: list[tuple[str, str]]) -> None:
        """Set the fallback chain for automatic failover."""
        self._fallback_chain = [self._make_key(p, m) for p, m in chain]
        logger.info(f"Fallback chain: {' → '.join(self._fallback_chain)}")

    @property
    def active_provider(self) -> BaseModelProvider:
        """Get the currently active provider."""
        if not self._active_key or self._active_key not in self._providers:
            raise RuntimeError("No active model provider")
        return self._providers[self._active_key]

    @property
    def active_name(self) -> str:
        """Get the name of the active provider."""
        return self._active_key or "none"

    def chat(self, messages: list[dict], **kwargs) -> ModelResponse:
        """
        Chat using the active provider with automatic fallback.

        If the active provider fails, tries the fallback chain.
        """
        # Try active provider first
        providers_to_try = [self._active_key] + [
            k for k in self._fallback_chain if k != self._active_key
        ]

        last_error = None
        for key in providers_to_try:
            if key not in self._providers:
                continue
            provider = self._providers[key]
            try:
                response = provider.chat(messages, **kwargs)
                logger.info(f"Chat completed via {key} ({response.latency_ms:.0f}ms, {response.tokens_used} tokens)")
                return response
            except Exception as e:
                logger.warning(f"Provider {key} failed: {e}")
                last_error = e

        raise RuntimeError(f"All providers failed. Last error: {last_error}")

    def stream(self, messages: list[dict], **kwargs) -> Generator[str, None, None]:
        """Stream from the active provider."""
        yield from self.active_provider.stream(messages, **kwargs)

    def complete(self, prompt: str, **kwargs) -> ModelResponse:
        """Convenience: single-prompt completion through the manager."""
        return self.chat([{"role": "user", "content": prompt}], **kwargs)

    def list_providers(self) -> list[dict]:
        """List all registered providers with availability status."""
        result = []
        for key, provider in self._providers.items():
            result.append({
                "key": key,
                "provider": provider.config.provider,
                "model": provider.config.model_name,
                "active": key == self._active_key,
                "available": provider.is_available(),
            })
        return result

    def __len__(self) -> int:
        return len(self._providers)

    def __repr__(self) -> str:
        return f"ModelManager(providers={len(self._providers)}, active={self._active_key})"
