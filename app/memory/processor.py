"""
MemoryProcessor — Converts interactions into structured memory documents.

Takes raw interaction data (query, response, tool, steps) and produces
a MemoryDocument with extracted metadata, importance scoring, tags,
and insights. Also persists markdown files to disk.
"""

from __future__ import annotations

import os
import re
import json
import logging
from datetime import datetime, timezone
from typing import Optional

from app.config import MEMORY_DIR
from app.memory.schemas import MemoryDocument, MemoryMetadata

logger = logging.getLogger("agent.memory.processor")

MEMORIES_DIR = os.path.join(MEMORY_DIR, "documents")
MEMORIES_INDEX = os.path.join(MEMORY_DIR, "index.json")


class MemoryProcessor:
    """
    Processes raw interactions into structured MemoryDocuments.

    Handles:
      - Metadata extraction (tags, topic, importance)
      - Markdown document generation
      - Persistent file storage
      - Document indexing
    """

    def __init__(self, base_dir: str = MEMORIES_DIR):
        self.base_dir = base_dir
        self._index_path = os.path.join(base_dir, "..", "index.json")
        self._index: list[dict] = []
        self._categories = {
            "sessions", "projects", "research",
            "coding", "reasoning", "reflections",
            "summaries", "archives",
        }
        self._ensure_dirs()
        self._load_index()

    def _ensure_dirs(self) -> None:
        for cat in self._categories:
            os.makedirs(os.path.join(self.base_dir, cat), exist_ok=True)

    def _load_index(self) -> None:
        if os.path.exists(self._index_path):
            try:
                with open(self._index_path, "r", encoding="utf-8") as f:
                    self._index = json.load(f)
            except (json.JSONDecodeError, Exception):
                self._index = []

    def _save_index(self) -> None:
        os.makedirs(os.path.dirname(self._index_path), exist_ok=True)
        with open(self._index_path, "w", encoding="utf-8") as f:
            json.dump(self._index, f, indent=2, default=str)

    # ─── Processing ─────────────────────────────────────────────

    def process_interaction(
        self,
        query: str,
        response: str,
        tool_used: str = "",
        steps: list = None,
        confidence: float = 0.5,
        session_id: str = "",
        persona: str = "default",
        policy: str = "balanced",
        model: str = "",
    ) -> MemoryDocument:
        """Convert a raw interaction into a MemoryDocument and persist it."""
        tags = self._extract_tags(query, response)
        topic = self._extract_topic(query)
        importance = self._calculate_importance(query, response, confidence, tags)
        category = self._classify_category(query, tool_used, tags)
        insights = self._extract_insights(response)
        reasoning = [s if isinstance(s, str) else str(s) for s in (steps or [])]

        metadata = MemoryMetadata(
            session_id=session_id,
            topic=topic,
            tags=tags,
            importance_score=importance,
            persona=persona,
            reasoning_policy=policy,
            model_used=model,
            retrieval_confidence=confidence,
            memory_type="episodic" if steps else "semantic",
        )

        doc = MemoryDocument(
            title=self._generate_title(query),
            query=query,
            reasoning=reasoning[:10],
            response=response[:3000],
            insights=insights,
            tool_used=tool_used,
            confidence=confidence,
            metadata=metadata,
        )

        # Persist
        self._save_document(doc, category)
        logger.info(f"Processed memory: {doc.id} — {doc.title[:50]} (importance={importance:.2f})")
        return doc

    # ─── Tag Extraction ─────────────────────────────────────────

    def _extract_tags(self, query: str, response: str) -> list[str]:
        """Extract relevant tags from query and response."""
        tag_keywords = {
            "machine learning": "ML", "deep learning": "DL",
            "neural network": "NN", "natural language": "NLP",
            "computer vision": "CV", "reinforcement learning": "RL",
            "rag": "RAG", "retrieval": "RAG",
            "python": "Python", "javascript": "JavaScript",
            "api": "API", "database": "Database",
            "algorithm": "Algorithms", "data structure": "DSA",
            "reflection": "Reflection", "memory": "Memory",
            "embedding": "Embeddings", "vector": "Vectors",
            "prompt": "Prompting", "agent": "Agents",
            "math": "Math", "calcul": "Math",
            "search": "Search", "wikipedia": "Search",
        }
        combined = f"{query} {response}".lower()
        tags = []
        for keyword, tag in tag_keywords.items():
            if keyword in combined and tag not in tags:
                tags.append(tag)
        return tags[:8]

    def _extract_topic(self, query: str) -> str:
        """Extract the main topic from a query."""
        stopwords = {"what", "is", "are", "how", "why", "the", "a", "an",
                      "of", "in", "to", "for", "and", "or", "do", "does",
                      "can", "could", "would", "should", "tell", "me", "about"}
        words = re.findall(r'\b[a-zA-Z]{3,}\b', query.lower())
        meaningful = [w for w in words if w not in stopwords]
        return " ".join(meaningful[:4]) if meaningful else query[:30]

    def _extract_insights(self, response: str) -> list[str]:
        """Extract key insights from the response."""
        sentences = re.split(r'[.!?]\s+', response)
        insights = []
        insight_signals = ["important", "key", "note", "significant",
                           "because", "therefore", "means that", "result"]
        for s in sentences:
            s = s.strip()
            if len(s) > 20 and any(sig in s.lower() for sig in insight_signals):
                insights.append(s[:200])
            if len(insights) >= 5:
                break
        # If no signal-based insights, take the first substantive sentence
        if not insights and sentences:
            for s in sentences:
                if len(s.strip()) > 30:
                    insights.append(s.strip()[:200])
                    break
        return insights

    # ─── Importance Scoring ─────────────────────────────────────

    def _calculate_importance(
        self, query: str, response: str, confidence: float, tags: list[str]
    ) -> float:
        """Calculate importance score for a memory (0.0 to 1.0)."""
        score = 0.0

        # Base confidence contribution (30%)
        score += confidence * 0.3

        # Response length/quality (20%)
        resp_len = len(response)
        if resp_len > 500:
            score += 0.2
        elif resp_len > 200:
            score += 0.12
        elif resp_len > 50:
            score += 0.06

        # Tag richness — more tags means more conceptually dense (20%)
        score += min(len(tags) / 5, 1.0) * 0.2

        # Query complexity (15%)
        word_count = len(query.split())
        if word_count > 15:
            score += 0.15
        elif word_count > 8:
            score += 0.10
        elif word_count > 4:
            score += 0.05

        # Conceptual keywords boost (15%)
        concept_words = {"architecture", "design", "system", "pattern",
                         "algorithm", "strategy", "framework", "pipeline"}
        if any(w in query.lower() for w in concept_words):
            score += 0.15

        return min(1.0, round(score, 2))

    # ─── Category Classification ────────────────────────────────

    def _classify_category(self, query: str, tool: str, tags: list[str]) -> str:
        """Classify which memory folder this belongs to."""
        q = query.lower()
        if any(t in tags for t in ["Python", "JavaScript"]):
            return "coding"
        if tool == "search" or "Search" in tags:
            return "research"
        if tool == "calculate" or "Math" in tags:
            return "reasoning"
        if "reflect" in q or "Reflection" in tags:
            return "reflections"
        if "project" in q or "build" in q or "implement" in q:
            return "projects"
        return "sessions"

    def _generate_title(self, query: str) -> str:
        """Generate a title from the query."""
        title = query.strip()
        if len(title) > 60:
            title = title[:57] + "..."
        return title.title()

    # ─── Persistence ────────────────────────────────────────────

    def _save_document(self, doc: MemoryDocument, category: str) -> None:
        """Save the markdown document to disk and update the index."""
        cat_dir = os.path.join(self.base_dir, category)
        os.makedirs(cat_dir, exist_ok=True)

        filename = f"{doc.id}.md"
        filepath = os.path.join(cat_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(doc.to_markdown())

        # Update index
        self._index.append({
            "id": doc.id,
            "title": doc.title,
            "topic": doc.metadata.topic,
            "category": category,
            "tags": doc.metadata.tags,
            "importance": doc.metadata.importance_score,
            "timestamp": doc.metadata.timestamp.isoformat(),
            "filepath": filepath,
            "has_embedding": doc.embedding_ref is not None,
        })
        self._save_index()

    # ─── Retrieval ──────────────────────────────────────────────

    def get_all_documents(self) -> list[dict]:
        """Get all indexed documents."""
        return list(self._index)

    def get_by_category(self, category: str) -> list[dict]:
        """Get documents by category."""
        return [d for d in self._index if d.get("category") == category]

    def get_by_tag(self, tag: str) -> list[dict]:
        """Get documents by tag."""
        return [d for d in self._index if tag in d.get("tags", [])]

    def get_stats(self) -> dict:
        """Get memory processor statistics."""
        cats = {}
        for d in self._index:
            cat = d.get("category", "unknown")
            cats[cat] = cats.get(cat, 0) + 1
        return {
            "total_documents": len(self._index),
            "categories": cats,
            "avg_importance": (
                sum(d.get("importance", 0) for d in self._index) / len(self._index)
                if self._index else 0
            ),
        }
