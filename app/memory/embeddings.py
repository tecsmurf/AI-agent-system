"""
EmbeddingEngine — Multi-provider embedding generation.

Converts text into semantic vector representations for similarity search.
Supports Ollama, OpenAI, and a TF-IDF fallback for zero-dependency operation.
"""

from __future__ import annotations

import os
import re
import math
import logging
import hashlib
from abc import ABC, abstractmethod
from collections import Counter

logger = logging.getLogger("agent.memory.embeddings")


class BaseEmbeddingProvider(ABC):
    """Abstract embedding provider interface."""

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        """Generate an embedding vector for the given text."""
        ...

    @abstractmethod
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this provider is usable."""
        ...

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return the dimensionality of the embedding vectors."""
        ...


class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    """Generate embeddings via Ollama's local embedding models."""

    def __init__(self, model: str = "nomic-embed-text"):
        self.model = model

    def embed(self, text: str) -> list[float]:
        import ollama
        response = ollama.embed(model=self.model, input=text)
        embeddings = response.get("embeddings", [])
        return embeddings[0] if embeddings else []

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        import ollama
        response = ollama.embed(model=self.model, input=texts)
        return response.get("embeddings", [])

    def is_available(self) -> bool:
        try:
            import ollama
            ollama.embed(model=self.model, input="test")
            return True
        except Exception:
            return False

    @property
    def dimension(self) -> int:
        return 768  # nomic-embed-text default


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    """Generate embeddings via OpenAI's API."""

    def __init__(self, model: str = "text-embedding-3-small"):
        self.model = model
        self.api_key = os.environ.get("OPENAI_API_KEY", "")

    def embed(self, text: str) -> list[float]:
        from openai import OpenAI
        client = OpenAI(api_key=self.api_key)
        response = client.embeddings.create(input=text, model=self.model)
        return response.data[0].embedding

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        from openai import OpenAI
        client = OpenAI(api_key=self.api_key)
        response = client.embeddings.create(input=texts, model=self.model)
        return [d.embedding for d in response.data]

    def is_available(self) -> bool:
        return bool(self.api_key)

    @property
    def dimension(self) -> int:
        return 1536


class TFIDFEmbeddingProvider(BaseEmbeddingProvider):
    """
    Simple TF-IDF based embedding — zero external dependencies.

    Uses a fixed vocabulary hash to create sparse-like dense vectors.
    Not as good as neural embeddings but works everywhere.
    """

    def __init__(self, dimension: int = 256):
        self._dim = dimension

    def embed(self, text: str) -> list[float]:
        return self._tfidf_vector(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self._tfidf_vector(t) for t in texts]

    def is_available(self) -> bool:
        return True  # Always available, no external deps

    @property
    def dimension(self) -> int:
        return self._dim

    def _tfidf_vector(self, text: str) -> list[float]:
        """Create a hash-based TF-IDF vector."""
        words = re.findall(r'\b[a-z]{2,}\b', text.lower())
        if not words:
            return [0.0] * self._dim

        vec = [0.0] * self._dim
        counts = Counter(words)
        total = len(words)

        for word, count in counts.items():
            # Hash word to a bucket index
            h = int(hashlib.md5(word.encode()).hexdigest(), 16)
            idx = h % self._dim
            # TF component
            tf = count / total
            # IDF approximation (longer words are rarer, more informative)
            idf = 1.0 + math.log(1 + len(word) / 3)
            vec[idx] += tf * idf

        # L2 normalize
        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]

        return vec


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


class EmbeddingEngine:
    """
    Unified embedding engine with automatic provider selection.

    Tries providers in order: Ollama → OpenAI → TF-IDF fallback.
    """

    def __init__(self, preferred_provider: str = "auto"):
        self._providers: dict[str, BaseEmbeddingProvider] = {
            "ollama": OllamaEmbeddingProvider(),
            "openai": OpenAIEmbeddingProvider(),
            "tfidf": TFIDFEmbeddingProvider(),
        }
        self._active: BaseEmbeddingProvider | None = None
        self._active_name: str = ""

        if preferred_provider != "auto" and preferred_provider in self._providers:
            p = self._providers[preferred_provider]
            if p.is_available():
                self._active = p
                self._active_name = preferred_provider
                logger.info(f"Embedding provider: {preferred_provider}")
                return

        # Auto-select best available
        for name in ["ollama", "openai", "tfidf"]:
            p = self._providers[name]
            if p.is_available():
                self._active = p
                self._active_name = name
                logger.info(f"Embedding provider (auto): {name}")
                return

    @property
    def provider_name(self) -> str:
        return self._active_name

    @property
    def dimension(self) -> int:
        return self._active.dimension if self._active else 256

    def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        if not self._active:
            return [0.0] * 256
        try:
            return self._active.embed(text)
        except Exception as e:
            logger.error(f"Embedding failed ({self._active_name}): {e}")
            # Fallback to TF-IDF
            return self._providers["tfidf"].embed(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        if not self._active:
            return [[0.0] * 256 for _ in texts]
        try:
            return self._active.embed_batch(texts)
        except Exception as e:
            logger.error(f"Batch embedding failed: {e}")
            return self._providers["tfidf"].embed_batch(texts)

    def similarity(self, text_a: str, text_b: str) -> float:
        """Compute semantic similarity between two texts."""
        vec_a = self.embed(text_a)
        vec_b = self.embed(text_b)
        return cosine_similarity(vec_a, vec_b)
