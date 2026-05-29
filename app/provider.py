"""
Model Provider — Singleton access to the active LLM provider.

Every module that needs to call an LLM imports `get_model_manager()` from here
instead of directly importing ollama. This is the ONLY place where the
model provider is created, ensuring a single point of configuration.

To switch models, change LLM_PROVIDER and LLM_MODEL in config.py,
or call `get_model_manager().set_active("provider", "model")` at runtime.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.config import LLM_MODEL, LLM_PROVIDER, LLM_TEMPERATURE, LLM_MAX_TOKENS
from app.models.base import ModelConfig
from app.models.model_manager import ModelManager

logger = logging.getLogger("agent.provider")

_manager: Optional[ModelManager] = None


def get_model_manager() -> ModelManager:
    """
    Get (or create) the singleton ModelManager.

    On first call, initializes the default provider from config.
    Subsequent calls return the same instance.
    """
    global _manager
    if _manager is not None:
        return _manager

    _manager = ModelManager()

    # Register the default provider from config
    config = ModelConfig(
        provider=LLM_PROVIDER,
        model_name=LLM_MODEL,
        temperature=LLM_TEMPERATURE,
        max_tokens=LLM_MAX_TOKENS,
    )

    provider = _create_provider(config)
    _manager.register(provider)
    logger.info(f"Model provider initialized: {LLM_PROVIDER}/{LLM_MODEL}")

    return _manager


def _create_provider(config: ModelConfig):
    """Create the appropriate provider based on config.provider."""
    name = config.provider.lower()

    if name == "ollama":
        from app.models.ollama_model import OllamaProvider
        return OllamaProvider(config)

    elif name == "openai":
        from app.models.openai_model import OpenAIProvider
        return OpenAIProvider(config)

    elif name == "groq":
        from app.models.groq_model import GroqProvider
        return GroqProvider(config)

    elif name == "anthropic":
        from app.models.anthropic_model import AnthropicProvider
        return AnthropicProvider(config)

    elif name == "huggingface":
        from app.models.huggingface_model import HuggingFaceProvider
        return HuggingFaceProvider(config)

    else:
        raise ValueError(f"Unknown provider: {name}. Use: ollama, openai, groq, anthropic, huggingface")


def add_provider(provider_name: str, model_name: str, **kwargs) -> None:
    """
    Register an additional provider at runtime.

    Example:
        add_provider("groq", "llama3-70b-8192", api_key="gsk_...")
    """
    mgr = get_model_manager()
    config = ModelConfig(
        provider=provider_name,
        model_name=model_name,
        temperature=kwargs.get("temperature", LLM_TEMPERATURE),
        max_tokens=kwargs.get("max_tokens", LLM_MAX_TOKENS),
        api_key=kwargs.get("api_key"),
        base_url=kwargs.get("base_url"),
    )
    provider = _create_provider(config)
    mgr.register(provider)


def switch_model(provider_name: str, model_name: str) -> None:
    """
    Switch the active model at runtime.

    If the provider isn't registered yet, it will be auto-registered.
    """
    mgr = get_model_manager()
    key = f"{provider_name}/{model_name}"

    # Auto-register if needed
    if key not in [p["key"] for p in mgr.list_providers()]:
        add_provider(provider_name, model_name)

    mgr.set_active(provider_name, model_name)
    logger.info(f"Switched to: {key}")


def chat(prompt: str, **kwargs) -> str:
    """Quick helper: send a prompt and get a response string."""
    mgr = get_model_manager()
    response = mgr.complete(prompt, **kwargs)
    return response.content


def chat_messages(messages: list[dict], **kwargs):
    """Send chat messages and get the full ModelResponse."""
    mgr = get_model_manager()
    return mgr.chat(messages, **kwargs)
