"""
OpenAIProvider — Cloud LLM provider via OpenAI API.

Supports GPT-4, GPT-3.5-turbo, and any OpenAI-compatible endpoint.
Requires OPENAI_API_KEY environment variable or explicit api_key in config.
"""

from __future__ import annotations

import os
import time
import logging
from typing import Generator

from app.models.base import BaseModelProvider, ModelConfig, ModelResponse

logger = logging.getLogger("agent.models.openai")


class OpenAIProvider(BaseModelProvider):
    """OpenAI API provider."""

    def _get_client(self):
        """Lazy-initialize the OpenAI client."""
        try:
            import openai
            api_key = self.config.api_key or os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not set")
            return openai.OpenAI(
                api_key=api_key,
                base_url=self.config.base_url,
            )
        except ImportError:
            raise ImportError("Install openai: pip install openai")

    def chat(self, messages: list[dict], **kwargs) -> ModelResponse:
        """Send a chat completion via OpenAI."""
        client = self._get_client()
        start = time.perf_counter()

        response = client.chat.completions.create(
            model=self.config.model_name,
            messages=messages,
            temperature=kwargs.get("temperature", self.config.temperature),
            max_tokens=kwargs.get("max_tokens", self.config.max_tokens),
        )
        latency = (time.perf_counter() - start) * 1000

        content = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else 0

        return ModelResponse(
            content=content,
            model=self.config.model_name,
            provider="openai",
            tokens_used=tokens,
            latency_ms=round(latency, 1),
            raw_response=response.model_dump(),
        )

    def stream(self, messages: list[dict], **kwargs) -> Generator[str, None, None]:
        """Stream tokens from OpenAI."""
        client = self._get_client()
        try:
            stream = client.chat.completions.create(
                model=self.config.model_name,
                messages=messages,
                temperature=kwargs.get("temperature", self.config.temperature),
                stream=True,
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"OpenAI stream failed: {e}")
            yield f"[Error: {e}]"

    def is_available(self) -> bool:
        """Check if OpenAI API key is configured."""
        api_key = self.config.api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("OPENAI_API_KEY not set")
            return False
        return True
