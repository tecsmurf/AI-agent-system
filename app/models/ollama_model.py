"""
OllamaProvider — Local LLM provider via Ollama.

Primary provider for the agent system. Supports all models
available through `ollama pull`.
"""

from __future__ import annotations

import time
import logging
from typing import Generator

from app.models.base import BaseModelProvider, ModelConfig, ModelResponse

logger = logging.getLogger("agent.models.ollama")


class OllamaProvider(BaseModelProvider):
    """Ollama local LLM provider."""

    def chat(self, messages: list[dict], **kwargs) -> ModelResponse:
        """Send a chat completion via Ollama."""
        import ollama

        start = time.perf_counter()
        try:
            response = ollama.chat(
                model=self.config.model_name,
                messages=messages,
                options={
                    "temperature": kwargs.get("temperature", self.config.temperature),
                    "num_predict": kwargs.get("max_tokens", self.config.max_tokens),
                },
            )
            latency = (time.perf_counter() - start) * 1000

            content = response["message"]["content"]
            tokens = response.get("eval_count", 0) + response.get("prompt_eval_count", 0)

            return ModelResponse(
                content=content,
                model=self.config.model_name,
                provider="ollama",
                tokens_used=tokens,
                latency_ms=round(latency, 1),
                raw_response=dict(response),
            )
        except Exception as e:
            latency = (time.perf_counter() - start) * 1000
            logger.error(f"Ollama chat failed: {e}")
            raise

    def stream(self, messages: list[dict], **kwargs) -> Generator[str, None, None]:
        """Stream tokens from Ollama."""
        import ollama

        try:
            stream = ollama.chat(
                model=self.config.model_name,
                messages=messages,
                stream=True,
                options={
                    "temperature": kwargs.get("temperature", self.config.temperature),
                },
            )
            for chunk in stream:
                yield chunk["message"]["content"]
        except Exception as e:
            logger.error(f"Ollama stream failed: {e}")
            yield f"[Error: {e}]"

    def is_available(self) -> bool:
        """Check if Ollama is running and the model is available."""
        try:
            import ollama
            models = ollama.list()
            model_names = [m.get("name", "").split(":")[0] for m in models.get("models", [])]
            available = self.config.model_name in model_names
            if not available:
                logger.warning(
                    f"Model '{self.config.model_name}' not found. "
                    f"Available: {model_names}"
                )
            return available
        except Exception as e:
            logger.error(f"Ollama not available: {e}")
            return False
