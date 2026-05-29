"""
AdvancedMemory — Multi-tier memory system.

Implements four types of memory:
  - Short-term: current session interactions
  - Long-term: persistent storage across sessions
  - Episodic: specific interaction episodes with full context
  - Semantic: keyword-indexed conceptual knowledge
"""

from __future__ import annotations

import logging
from typing import Optional
from collections import defaultdict

from app.models import MemoryEntry

logger = logging.getLogger("agent.memory.advanced")


class ShortTermMemory:
    """
    Short-term memory — current session buffer.

    Holds only the recent interactions from the current session.
    Cleared when the session ends.
    """

    def __init__(self, max_size: int = 20):
        self.max_size = max_size
        self._buffer: list[MemoryEntry] = []

    def add(self, entry: MemoryEntry) -> None:
        self._buffer.append(entry)
        if len(self._buffer) > self.max_size:
            self._buffer = self._buffer[-self.max_size:]

    def get_recent(self, n: int = 5) -> list[MemoryEntry]:
        return self._buffer[-n:]

    def search(self, keyword: str) -> list[MemoryEntry]:
        kw = keyword.lower()
        return [e for e in self._buffer if kw in e.query.lower() or kw in e.response.lower()]

    def clear(self) -> None:
        self._buffer.clear()

    def __len__(self) -> int:
        return len(self._buffer)


class LongTermMemory:
    """
    Long-term memory — persistent store wrapper.

    Wraps the StructuredMemory for long-term access patterns.
    Provides cross-session search and analytics.
    """

    def __init__(self, store):
        self._store = store

    def recall(self, query: str) -> Optional[MemoryEntry]:
        """Find the best matching past interaction."""
        return self._store.find_by_query(query)

    def recall_similar(self, keyword: str, limit: int = 5) -> list[MemoryEntry]:
        """Search for similar past interactions."""
        return self._store.search(keyword)[:limit]

    def get_all_sessions(self) -> list[str]:
        """Get all unique session IDs."""
        sessions = set()
        for entry in self._store.get_all():
            if entry.session_id:
                sessions.add(entry.session_id)
        return sorted(sessions)

    def get_stats(self) -> dict:
        """Get memory statistics."""
        entries = self._store.get_all()
        tools_used = defaultdict(int)
        for e in entries:
            tools_used[e.tool_used] += 1

        return {
            "total_entries": len(entries),
            "unique_sessions": len(self.get_all_sessions()),
            "tools_used": dict(tools_used),
            "avg_confidence": (
                sum(e.confidence for e in entries) / len(entries)
                if entries else 0
            ),
        }


class EpisodicMemory:
    """
    Episodic memory — stores complete interaction episodes.

    An episode is a full query-reasoning-response chain,
    including all intermediate steps. Useful for learning
    from past successes and failures.
    """

    def __init__(self, max_episodes: int = 100):
        self.max_episodes = max_episodes
        self._episodes: list[dict] = []

    def record_episode(
        self,
        query: str,
        response: str,
        tool_used: str,
        steps: list,
        confidence: float,
        success: bool = True,
    ) -> None:
        """Record a complete interaction episode."""
        episode = {
            "query": query,
            "response": response[:500],
            "tool_used": tool_used,
            "step_count": len(steps),
            "confidence": confidence,
            "success": success,
        }
        self._episodes.append(episode)
        if len(self._episodes) > self.max_episodes:
            self._episodes = self._episodes[-self.max_episodes:]

    def get_similar_episodes(self, query: str, limit: int = 3) -> list[dict]:
        """Find episodes with similar queries."""
        query_lower = query.lower()
        scored = []
        for ep in self._episodes:
            # Simple word overlap scoring
            ep_words = set(ep["query"].lower().split())
            q_words = set(query_lower.split())
            overlap = len(ep_words & q_words)
            if overlap > 0:
                scored.append((overlap, ep))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [ep for _, ep in scored[:limit]]

    def get_success_rate(self) -> float:
        """Calculate the overall success rate."""
        if not self._episodes:
            return 0.0
        successes = sum(1 for ep in self._episodes if ep["success"])
        return successes / len(self._episodes)

    def __len__(self) -> int:
        return len(self._episodes)


class SemanticMemory:
    """
    Semantic memory — keyword-indexed conceptual knowledge.

    Stores concepts and their associations. Acts as the agent's
    "knowledge base" of things it has learned.
    """

    def __init__(self):
        self._concepts: dict[str, list[str]] = defaultdict(list)

    def learn(self, concept: str, knowledge: str) -> None:
        """Associate knowledge with a concept."""
        concept_key = concept.lower().strip()
        if knowledge not in self._concepts[concept_key]:
            self._concepts[concept_key].append(knowledge[:500])
            logger.debug(f"Learned about '{concept_key}': {knowledge[:50]}...")

    def recall(self, concept: str) -> list[str]:
        """Recall all knowledge about a concept."""
        return self._concepts.get(concept.lower().strip(), [])

    def search(self, keyword: str) -> dict[str, list[str]]:
        """Search for concepts matching a keyword."""
        kw = keyword.lower()
        matches = {}
        for concept, knowledge_list in self._concepts.items():
            if kw in concept:
                matches[concept] = knowledge_list
        return matches

    def get_all_concepts(self) -> list[str]:
        """Get all known concepts."""
        return sorted(self._concepts.keys())

    def __len__(self) -> int:
        return len(self._concepts)


class MemorySystem:
    """
    Unified memory system that combines all memory types.

    Provides a single interface for the agent to interact with
    short-term, long-term, episodic, and semantic memory.
    """

    def __init__(self, store):
        self.short_term = ShortTermMemory()
        self.long_term = LongTermMemory(store)
        self.episodic = EpisodicMemory()
        self.semantic = SemanticMemory()
        self._store = store

    def store_interaction(self, entry: MemoryEntry, steps: list = None, success: bool = True) -> None:
        """Store an interaction across all memory tiers."""
        # Short-term
        self.short_term.add(entry)

        # Long-term (persistent)
        self._store.store(entry)

        # Episodic
        self.episodic.record_episode(
            query=entry.query,
            response=entry.response,
            tool_used=entry.tool_used,
            steps=steps or [],
            confidence=entry.confidence,
            success=success,
        )

        # Semantic — extract concepts
        words = entry.query.lower().split()
        if len(words) >= 2:
            # Use the query as a concept key
            self.semantic.learn(entry.query, entry.response[:300])

    def recall(self, query: str) -> dict:
        """Recall from all memory types."""
        return {
            "short_term": self.short_term.search(query),
            "long_term": self.long_term.recall_similar(query),
            "episodic": self.episodic.get_similar_episodes(query),
            "semantic": self.semantic.recall(query),
        }

    def get_stats(self) -> dict:
        """Get combined memory statistics."""
        return {
            "short_term_size": len(self.short_term),
            "long_term": self.long_term.get_stats(),
            "episodes": len(self.episodic),
            "episode_success_rate": f"{self.episodic.get_success_rate():.0%}",
            "concepts_learned": len(self.semantic),
        }
