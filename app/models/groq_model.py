"""
GroqProvider — Ultra-fast cloud LLM provider via Groq API.

Groq uses the same API format as OpenAI but with a different base URL.
Requires GROQ_API_KEY environment variable.
"""

from __future__ import annotations

import os
import time
import logging
from typing import Generator

from app.models.base import BaseModelProvider, ModelConfig, ModelResponse

logger = logging.getLogger("agent.models.groq")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"


class GroqProvider(BaseModelProvider):
    """Groq API provider — OpenAI-compatible fast inference."""

    def _get_client(self):
        """Lazy-initialize the Groq client (uses OpenAI SDK)."""
        try:
            import openai
            api_key = self.config.api_key or os.getenv("GROQ_API_KEY")
            if not api_key:
                raise ValueError("GROQ_API_KEY not set")
            return openai.OpenAI(
                api_key=api_key,
                base_url=self.config.base_url or GROQ_BASE_URL,
            )
        except ImportError:
            raise ImportError("Install openai: pip install openai")

    def chat(self, messages: list[dict], **kwargs) -> ModelResponse:
        """Send a chat completion via Groq."""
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
            provider="groq",
            tokens_used=tokens,
            latency_ms=round(latency, 1),
            raw_response=response.model_dump(),
        )

    def stream(self, messages: list[dict], **kwargs) -> Generator[str, None, None]:
        """Stream tokens from Groq."""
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
            logger.error(f"Groq stream failed: {e}")
            yield f"[Error: {e}]"

    def is_available(self) -> bool:
        """Check if Groq API key is configured."""
        api_key = self.config.api_key or os.getenv("GROQ_API_KEY")
        if not api_key:
            logger.warning("GROQ_API_KEY not set")
            return False
        return True
