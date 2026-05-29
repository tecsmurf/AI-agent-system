"""
HuggingFaceProvider — Cloud LLM provider via HuggingFace Inference API.

Supports any model hosted on HuggingFace's inference endpoints.
Requires HF_API_KEY environment variable.
"""

from __future__ import annotations

import os
import time
import logging
from typing import Generator

import requests

from app.models.base import BaseModelProvider, ModelConfig, ModelResponse

logger = logging.getLogger("agent.models.huggingface")

HF_INFERENCE_URL = "https://api-inference.huggingface.co/models"


class HuggingFaceProvider(BaseModelProvider):
    """HuggingFace Inference API provider."""

    def _get_headers(self) -> dict:
        api_key = self.config.api_key or os.getenv("HF_API_KEY")
        if not api_key:
            raise ValueError("HF_API_KEY not set")
        return {"Authorization": f"Bearer {api_key}"}

    def chat(self, messages: list[dict], **kwargs) -> ModelResponse:
        """Send a completion via HuggingFace Inference API."""
        start = time.perf_counter()

        # Convert chat messages to a single prompt
        prompt = "\n".join(
            f"{m['role'].capitalize()}: {m['content']}" for m in messages
        )
        prompt += "\nAssistant:"

        url = f"{HF_INFERENCE_URL}/{self.config.model_name}"
        payload = {
            "inputs": prompt,
            "parameters": {
                "temperature": kwargs.get("temperature", self.config.temperature),
                "max_new_tokens": kwargs.get("max_tokens", self.config.max_tokens),
                "return_full_text": False,
            },
        }

        resp = requests.post(url, headers=self._get_headers(), json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        latency = (time.perf_counter() - start) * 1000

        content = data[0].get("generated_text", "") if isinstance(data, list) else ""

        return ModelResponse(
            content=content.strip(),
            model=self.config.model_name,
            provider="huggingface",
            tokens_used=0,
            latency_ms=round(latency, 1),
            raw_response=data if isinstance(data, dict) else {"results": data},
        )

    def stream(self, messages: list[dict], **kwargs) -> Generator[str, None, None]:
        """HuggingFace Inference API doesn't natively stream for all models."""
        try:
            response = self.chat(messages, **kwargs)
            # Simulate streaming by yielding word by word
            for word in response.content.split():
                yield word + " "
        except Exception as e:
            logger.error(f"HuggingFace failed: {e}")
            yield f"[Error: {e}]"

    def is_available(self) -> bool:
        """Check if HuggingFace API key is configured."""
        api_key = self.config.api_key or os.getenv("HF_API_KEY")
        if not api_key:
            logger.warning("HF_API_KEY not set")
            return False
        return True
