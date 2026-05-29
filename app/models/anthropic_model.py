"""
AnthropicProvider — Cloud LLM provider via Anthropic API.

Supports Claude models. Requires ANTHROPIC_API_KEY environment variable.
"""

from __future__ import annotations

import os
import time
import logging
from typing import Generator

from app.models.base import BaseModelProvider, ModelConfig, ModelResponse

logger = logging.getLogger("agent.models.anthropic")


class AnthropicProvider(BaseModelProvider):
    """Anthropic Claude API provider."""

    def _get_client(self):
        """Lazy-initialize the Anthropic client."""
        try:
            import anthropic
            api_key = self.config.api_key or os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not set")
            return anthropic.Anthropic(api_key=api_key)
        except ImportError:
            raise ImportError("Install anthropic: pip install anthropic")

    def chat(self, messages: list[dict], **kwargs) -> ModelResponse:
        """Send a message via Anthropic."""
        client = self._get_client()
        start = time.perf_counter()

        # Anthropic uses a different message format — extract system message
        system_msg = ""
        user_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                user_messages.append(msg)

        response = client.messages.create(
            model=self.config.model_name,
            max_tokens=kwargs.get("max_tokens", self.config.max_tokens),
            system=system_msg if system_msg else "You are a helpful assistant.",
            messages=user_messages,
        )
        latency = (time.perf_counter() - start) * 1000

        content = response.content[0].text if response.content else ""
        tokens = (response.usage.input_tokens or 0) + (response.usage.output_tokens or 0)

        return ModelResponse(
            content=content,
            model=self.config.model_name,
            provider="anthropic",
            tokens_used=tokens,
            latency_ms=round(latency, 1),
            raw_response={"id": response.id, "model": response.model},
        )

    def stream(self, messages: list[dict], **kwargs) -> Generator[str, None, None]:
        """Stream tokens from Anthropic."""
        client = self._get_client()
        try:
            system_msg = ""
            user_messages = []
            for msg in messages:
                if msg["role"] == "system":
                    system_msg = msg["content"]
                else:
                    user_messages.append(msg)

            with client.messages.stream(
                model=self.config.model_name,
                max_tokens=kwargs.get("max_tokens", self.config.max_tokens),
                system=system_msg if system_msg else "You are a helpful assistant.",
                messages=user_messages,
            ) as stream:
                for text in stream.text_stream:
                    yield text
        except Exception as e:
            logger.error(f"Anthropic stream failed: {e}")
            yield f"[Error: {e}]"

    def is_available(self) -> bool:
        """Check if Anthropic API key is configured."""
        api_key = self.config.api_key or os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            logger.warning("ANTHROPIC_API_KEY not set")
            return False
        return True
