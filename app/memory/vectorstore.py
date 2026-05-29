"""
VectorStore — Persistent vector database for semantic memory retrieval.

Supports ChromaDB (if installed) and a built-in JSON-backed store
that works with zero external dependencies.
"""

from __future__ import annotations

import os
import json
import logging
from abc import ABC, abstractmethod
from typing import Optional

from app.config import MEMORY_DIR
from app.memory.embeddings import cosine_similarity

logger = logging.getLogger("agent.memory.vectorstore")

VECTOR_DIR = os.path.join(MEMORY_DIR, "vectors")


class VectorSearchResult:
    """A single search result from the vector store."""

    def __init__(self, doc_id: str, score: float, text: str, metadata: dict = None):
        self.doc_id = doc_id
        self.score = score
        self.text = text
        self.metadata = metadata or {}

    def __repr__(self):
        return f"VectorResult(id={self.doc_id}, score={self.score:.3f})"


class BaseVectorStore(ABC):
    """Abstract vector store interface."""

    @abstractmethod
    def add(self, doc_id: str, embedding: list[float], text: str, metadata: dict = None) -> None: ...

    @abstractmethod
    def search(self, query_embedding: list[float], top_k: int = 5) -> list[VectorSearchResult]: ...

    @abstractmethod
    def delete(self, doc_id: str) -> bool: ...

    @abstractmethod
    def count(self) -> int: ...


class JSONVectorStore(BaseVectorStore):
    """
    JSON-backed vector store — zero external dependencies.

    Stores embeddings and metadata in a JSON file. Uses brute-force
    cosine similarity search. Suitable for up to ~10,000 documents.
    """

    def __init__(self, filepath: str = None):
        self.filepath = filepath or os.path.join(VECTOR_DIR, "vectors.json")
        self._data: dict[str, dict] = {}
        os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
        self._load()

    def _load(self) -> None:
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
                logger.info(f"Loaded {len(self._data)} vectors")
            except (json.JSONDecodeError, Exception) as e:
                logger.error(f"Failed to load vector store: {e}")
                self._data = {}

    def _save(self) -> None:
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(self._data, f, default=str)

    def add(self, doc_id: str, embedding: list[float], text: str, metadata: dict = None) -> None:
        self._data[doc_id] = {
            "embedding": embedding,
            "text": text[:1000],
            "metadata": metadata or {},
        }
        self._save()

    def search(self, query_embedding: list[float], top_k: int = 5) -> list[VectorSearchResult]:
        scored = []
        for doc_id, entry in self._data.items():
            score = cosine_similarity(query_embedding, entry["embedding"])
            scored.append(VectorSearchResult(
                doc_id=doc_id,
                score=score,
                text=entry["text"],
                metadata=entry.get("metadata", {}),
            ))
        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:top_k]

    def delete(self, doc_id: str) -> bool:
        if doc_id in self._data:
            del self._data[doc_id]
            self._save()
            return True
        return False

    def count(self) -> int:
        return len(self._data)

    def clear(self) -> None:
        self._data.clear()
        self._save()


class ChromaVectorStore(BaseVectorStore):
    """
    ChromaDB-backed vector store for production-scale retrieval.

    Requires: pip install chromadb
    """

    def __init__(self, collection_name: str = "agent_memory", persist_dir: str = None):
        self._persist_dir = persist_dir or os.path.join(VECTOR_DIR, "chromadb")
        self._collection_name = collection_name
        self._client = None
        self._collection = None
        self._init_client()

    def _init_client(self) -> None:
        try:
            import chromadb
            os.makedirs(self._persist_dir, exist_ok=True)
            self._client = chromadb.PersistentClient(path=self._persist_dir)
            self._collection = self._client.get_or_create_collection(
                name=self._collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(f"ChromaDB initialized: {self._collection.count()} documents")
        except ImportError:
            raise ImportError("chromadb not installed. Run: pip install chromadb")
        except Exception as e:
            raise RuntimeError(f"ChromaDB initialization failed: {e}")

    def add(self, doc_id: str, embedding: list[float], text: str, metadata: dict = None) -> None:
        self._collection.upsert(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[text[:1000]],
            metadatas=[metadata or {}],
        )

    def search(self, query_embedding: list[float], top_k: int = 5) -> list[VectorSearchResult]:
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self._collection.count() or 1),
        )
        output = []
        if results and results["ids"]:
            for i, doc_id in enumerate(results["ids"][0]):
                output.append(VectorSearchResult(
                    doc_id=doc_id,
                    score=1.0 - (results["distances"][0][i] if results["distances"] else 0),
                    text=results["documents"][0][i] if results["documents"] else "",
                    metadata=results["metadatas"][0][i] if results["metadatas"] else {},
                ))
        return output

    def delete(self, doc_id: str) -> bool:
        try:
            self._collection.delete(ids=[doc_id])
            return True
        except Exception:
            return False

    def count(self) -> int:
        return self._collection.count()


def create_vector_store(backend: str = "auto") -> BaseVectorStore:
    """
    Factory function to create the best available vector store.

    Args:
        backend: "json", "chromadb", or "auto" (tries chromadb first)
    """
    if backend == "json":
        return JSONVectorStore()

    if backend == "chromadb":
        return ChromaVectorStore()

    # Auto: try chromadb, fallback to json
    if backend == "auto":
        try:
            store = ChromaVectorStore()
            logger.info("Using ChromaDB vector store")
            return store
        except (ImportError, RuntimeError) as e:
            logger.info(f"ChromaDB not available ({e}), using JSON vector store")
            return JSONVectorStore()

    return JSONVectorStore()
