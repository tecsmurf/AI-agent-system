"""
SemanticRetrieval — Retrieval pipeline with ranking.

Combines vector similarity search with importance and recency scoring
to retrieve the most relevant memories for a given query.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

from app.memory.embeddings import EmbeddingEngine
from app.memory.vectorstore import BaseVectorStore, VectorSearchResult, create_vector_store

logger = logging.getLogger("agent.memory.retrieval")


class RetrievalResult:
    """A ranked retrieval result."""

    def __init__(self, doc_id: str, text: str, score: float,
                 semantic_score: float, importance: float, recency: float,
                 metadata: dict = None):
        self.doc_id = doc_id
        self.text = text
        self.score = score
        self.semantic_score = semantic_score
        self.importance = importance
        self.recency = recency
        self.metadata = metadata or {}

    def __repr__(self):
        return f"Retrieval(id={self.doc_id}, score={self.score:.3f})"


class SemanticRetriever:
    """
    Semantic retrieval pipeline with multi-factor ranking.

    Ranking formula:
        final_score = semantic_similarity * 0.6
                    + importance_score * 0.2
                    + recency_score * 0.2
    """

    def __init__(
        self,
        embedding_engine: EmbeddingEngine = None,
        vector_store: BaseVectorStore = None,
        semantic_weight: float = 0.6,
        importance_weight: float = 0.2,
        recency_weight: float = 0.2,
    ):
        self.embeddings = embedding_engine or EmbeddingEngine()
        self.store = vector_store or create_vector_store("auto")
        self.semantic_weight = semantic_weight
        self.importance_weight = importance_weight
        self.recency_weight = recency_weight

    # ─── Indexing ───────────────────────────────────────────────

    def index_document(self, doc_id: str, text: str, metadata: dict = None) -> None:
        """Generate embedding and store in vector DB."""
        embedding = self.embeddings.embed(text)
        self.store.add(doc_id, embedding, text, metadata or {})
        logger.debug(f"Indexed document: {doc_id}")

    def index_batch(self, documents: list[dict]) -> int:
        """Index multiple documents. Each dict needs: id, text, metadata."""
        count = 0
        texts = [d["text"] for d in documents]
        embeddings = self.embeddings.embed_batch(texts)
        for doc, emb in zip(documents, embeddings):
            self.store.add(doc["id"], emb, doc["text"], doc.get("metadata", {}))
            count += 1
        logger.info(f"Indexed {count} documents in batch")
        return count

    # ─── Retrieval ──────────────────────────────────────────────

    def retrieve(self, query: str, top_k: int = 5, min_score: float = 0.1) -> list[RetrievalResult]:
        """
        Retrieve the most relevant memories for a query.

        Uses semantic similarity + importance + recency ranking.
        """
        query_embedding = self.embeddings.embed(query)
        raw_results = self.store.search(query_embedding, top_k=top_k * 2)

        now = datetime.now(timezone.utc)
        ranked = []

        for r in raw_results:
            semantic = r.score
            importance = r.metadata.get("importance", 0.5)

            # Recency scoring: newer = higher score
            ts_str = r.metadata.get("timestamp", "")
            recency = self._recency_score(ts_str, now)

            final = (
                semantic * self.semantic_weight
                + importance * self.importance_weight
                + recency * self.recency_weight
            )

            if final >= min_score:
                ranked.append(RetrievalResult(
                    doc_id=r.doc_id,
                    text=r.text,
                    score=round(final, 4),
                    semantic_score=round(semantic, 4),
                    importance=importance,
                    recency=round(recency, 4),
                    metadata=r.metadata,
                ))

        ranked.sort(key=lambda x: x.score, reverse=True)
        return ranked[:top_k]

    def build_context(self, query: str, top_k: int = 3, max_chars: int = 2000) -> str:
        """
        Retrieve relevant memories and format them as LLM context.

        Returns a string ready to inject into a prompt.
        """
        results = self.retrieve(query, top_k=top_k)
        if not results:
            return ""

        parts = ["[Retrieved Memories]"]
        chars = 0
        for r in results:
            snippet = r.text[:500]
            if chars + len(snippet) > max_chars:
                break
            parts.append(f"- (relevance={r.score:.2f}) {snippet}")
            chars += len(snippet)

        return "\n".join(parts)

    # ─── Helpers ────────────────────────────────────────────────

    def _recency_score(self, timestamp_str: str, now: datetime) -> float:
        """Calculate recency score (0.0 to 1.0). Recent = high."""
        if not timestamp_str:
            return 0.3
        try:
            ts = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            age_hours = (now - ts).total_seconds() / 3600
            # Decay: full score at 0h, half at 24h, ~0.1 at 7 days
            return max(0.05, 1.0 / (1.0 + age_hours / 24.0))
        except (ValueError, TypeError):
            return 0.3

    def get_stats(self) -> dict:
        return {
            "vector_count": self.store.count(),
            "embedding_provider": self.embeddings.provider_name,
            "embedding_dimension": self.embeddings.dimension,
        }
