"""
BaseModelProvider — Abstract interface for all LLM providers.

Every model provider (Ollama, OpenAI, Groq, etc.) implements this interface
so the agent is completely provider-agnostic.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Generator, Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger("agent.models.base")


class ModelConfig(BaseModel):
    """Configuration for a model provider."""
    provider: str                    # ollama, openai, groq, anthropic, huggingface
    model_name: str                  # mistral, gpt-4, llama3, etc.
    temperature: float = 0.3
    max_tokens: int = 2048
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    extra: dict[str, Any] = Field(default_factory=dict)


class ModelResponse(BaseModel):
    """Standardized response from any model provider."""
    content: str
    model: str
    provider: str
    tokens_used: int = 0
    latency_ms: float = 0.0
    raw_response: dict[str, Any] = Field(default_factory=dict)


class BaseModelProvider(ABC):
    """
    Abstract base class for all LLM providers.

    Every provider must implement:
      - chat(): synchronous completion
      - stream(): token-by-token streaming
      - is_available(): health check
    """

    def __init__(self, config: ModelConfig):
        self.config = config

    @property
    def name(self) -> str:
        return f"{self.config.provider}/{self.config.model_name}"

    @abstractmethod
    def chat(self, messages: list[dict], **kwargs) -> ModelResponse:
        """Send a chat completion request and return the full response."""
        ...

    @abstractmethod
    def stream(self, messages: list[dict], **kwargs) -> Generator[str, None, None]:
        """Stream tokens from the model one at a time."""
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider and model are available."""
        ...

    def complete(self, prompt: str, **kwargs) -> ModelResponse:
        """Convenience: single-prompt completion."""
        return self.chat([{"role": "user", "content": prompt}], **kwargs)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.name})"
