"""
KnowledgeProvider — Abstract knowledge retrieval abstraction.

Replaces direct Wikipedia dependency with a provider pattern
so the agent can search Wikipedia, the web, local docs, or vector DBs
through a uniform interface.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Optional

from pydantic import BaseModel, Field

logger = logging.getLogger("agent.knowledge")


class KnowledgeResult(BaseModel):
    """Standardized result from any knowledge provider."""
    content: str
    source: str            # e.g., "wikipedia", "web", "local_docs"
    title: str = ""
    url: Optional[str] = None
    relevance_score: float = 1.0
    metadata: dict = Field(default_factory=dict)


class BaseKnowledgeProvider(ABC):
    """Abstract base for all knowledge providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""
        ...

    @abstractmethod
    def search(self, query: str, limit: int = 3) -> list[KnowledgeResult]:
        """Search for knowledge matching the query."""
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider is available."""
        ...


class WikipediaProvider(BaseKnowledgeProvider):
    """Knowledge provider backed by Wikipedia API."""

    @property
    def name(self) -> str:
        return "wikipedia"

    def search(self, query: str, limit: int = 3) -> list[KnowledgeResult]:
        """Search Wikipedia and return summaries."""
        import urllib.parse
        import requests

        headers = {"User-Agent": "AI-Agent-System/2.0"}
        results = []

        try:
            # Search for matching articles
            search_url = (
                f"https://en.wikipedia.org/w/api.php"
                f"?action=query&list=search"
                f"&srsearch={urllib.parse.quote(query)}"
                f"&srlimit={limit}&format=json"
            )
            resp = requests.get(search_url, headers=headers, timeout=10)
            resp.raise_for_status()
            search_data = resp.json().get("query", {}).get("search", [])

            for item in search_data[:limit]:
                title = item["title"]
                # Fetch summary
                summary_url = (
                    f"https://en.wikipedia.org/api/rest_v1/page/summary/"
                    f"{urllib.parse.quote(title)}"
                )
                summary_resp = requests.get(summary_url, headers=headers, timeout=10)
                if summary_resp.status_code == 200:
                    data = summary_resp.json()
                    results.append(KnowledgeResult(
                        content=data.get("extract", ""),
                        source="wikipedia",
                        title=title,
                        url=data.get("content_urls", {}).get("desktop", {}).get("page", ""),
                    ))

        except Exception as e:
            logger.error(f"Wikipedia search failed: {e}")

        return results

    def is_available(self) -> bool:
        try:
            import requests
            resp = requests.get("https://en.wikipedia.org/api/rest_v1/", timeout=5)
            return resp.status_code == 200
        except Exception:
            return False


class LocalDocsProvider(BaseKnowledgeProvider):
    """Knowledge provider backed by local text files."""

    def __init__(self, docs_dir: str = "data/docs"):
        self.docs_dir = docs_dir

    @property
    def name(self) -> str:
        return "local_docs"

    def search(self, query: str, limit: int = 3) -> list[KnowledgeResult]:
        """Search local documents by keyword matching."""
        import os

        results = []
        if not os.path.exists(self.docs_dir):
            return results

        query_lower = query.lower()
        for filename in os.listdir(self.docs_dir):
            if not filename.endswith((".txt", ".md")):
                continue
            filepath = os.path.join(self.docs_dir, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
                if query_lower in content.lower():
                    results.append(KnowledgeResult(
                        content=content[:1000],
                        source="local_docs",
                        title=filename,
                        metadata={"filepath": filepath},
                    ))
            except Exception:
                continue

            if len(results) >= limit:
                break

        return results

    def is_available(self) -> bool:
        import os
        return os.path.exists(self.docs_dir)


class KnowledgeManager:
    """
    Manages multiple knowledge providers.

    Searches across all available providers and aggregates results,
    prioritized by relevance.
    """

    def __init__(self):
        self._providers: list[BaseKnowledgeProvider] = []

    def register(self, provider: BaseKnowledgeProvider) -> None:
        """Register a knowledge provider."""
        self._providers.append(provider)
        logger.info(f"Registered knowledge provider: {provider.name}")

    def search(self, query: str, limit: int = 5) -> list[KnowledgeResult]:
        """Search across all available providers."""
        all_results = []
        for provider in self._providers:
            if provider.is_available():
                try:
                    results = provider.search(query, limit=limit)
                    all_results.extend(results)
                except Exception as e:
                    logger.error(f"Provider {provider.name} failed: {e}")
        return all_results[:limit]

    def list_providers(self) -> list[dict]:
        """List all registered providers."""
        return [
            {"name": p.name, "available": p.is_available()}
            for p in self._providers
        ]
