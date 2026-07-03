"""
MemoryEvolution — Dynamic memory importance scoring.

Memories evolve over time through three mechanisms:
  - Decay: Importance decreases with age (like human forgetting)
  - Reinforcement: Accessing/citing a memory boosts its importance
  - Anchoring: Critical memories are locked at high importance permanently

This creates a living memory system where frequently-used, recent,
and explicitly-important knowledge stays prominent while stale,
low-value memories fade naturally.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Optional

from app.config import COGNITIVE_DIR, MEMORY_DECAY_RATE

logger = logging.getLogger("agent.cognitive.memory_evolution")

STATE_FILE = os.path.join(COGNITIVE_DIR, "evolution_state.json")


class MemoryEvolution:
    """
    Manages dynamic importance scoring for memories.

    Tracks access counts, anchored documents, and applies
    time-based decay to evolve memory importance scores.
    """

    def __init__(self, state_file: str = STATE_FILE):
        self._state_file = state_file
        self._access_counts: dict[str, int] = {}
        self._anchored: set[str] = set()
        self._importance_overrides: dict[str, float] = {}
        self._last_decay: Optional[datetime] = None
        self._total_cycles: int = 0
        self._load_state()

    # ─── Core Operations ────────────────────────────────────

    def decay(self, memories: list[dict], rate: float = MEMORY_DECAY_RATE) -> list[dict]:
        """
        Apply time-based decay to memory importance scores.

        Args:
            memories: List of dicts with 'doc_id', 'importance', 'timestamp' keys.
            rate: Decay rate per day (default from config).

        Returns:
            Updated memories with decayed importance scores.
        """
        now = datetime.now(timezone.utc)
        updated = []

        for mem in memories:
            doc_id = mem.get("doc_id", "")

            # Anchored memories don't decay
            if doc_id in self._anchored:
                updated.append(mem)
                continue

            importance = mem.get("importance", 0.5)
            ts = mem.get("timestamp")
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts)
                except (ValueError, TypeError):
                    ts = now

            if ts is None:
                ts = now

            # Ensure timezone-aware comparison
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)

            days_old = max(0, (now - ts).total_seconds() / 86400)
            decay_factor = max(0.01, 1.0 - (rate * days_old))
            new_importance = round(importance * decay_factor, 4)

            mem_copy = dict(mem)
            mem_copy["importance"] = new_importance
            updated.append(mem_copy)

        self._last_decay = now
        logger.debug(f"Decayed {len(memories)} memories with rate={rate}")
        return updated

    def reinforce(self, doc_id: str, boost: float = 0.1) -> float:
        """
        Boost importance when a memory is accessed or cited.

        Args:
            doc_id: The memory document ID.
            boost: How much to increase importance (additive).

        Returns:
            New access count for this document.
        """
        self._access_counts[doc_id] = self._access_counts.get(doc_id, 0) + 1
        current = self._importance_overrides.get(doc_id, 0.5)
        new_importance = min(1.0, current + boost)
        self._importance_overrides[doc_id] = round(new_importance, 4)
        self._save_state()

        logger.debug(
            f"Reinforced '{doc_id}': access={self._access_counts[doc_id]}, "
            f"importance={new_importance:.4f}"
        )
        return self._access_counts[doc_id]

    def anchor(self, doc_id: str) -> None:
        """
        Mark a memory as permanently important (immune to decay).

        Anchored memories represent critical knowledge that should
        never fade, like architectural decisions or key learnings.
        """
        self._anchored.add(doc_id)
        self._importance_overrides[doc_id] = 1.0
        self._save_state()
        logger.info(f"Anchored memory: {doc_id}")

    def unanchor(self, doc_id: str) -> None:
        """Remove anchor status from a memory."""
        self._anchored.discard(doc_id)
        self._save_state()

    def is_anchored(self, doc_id: str) -> bool:
        """Check if a memory is anchored."""
        return doc_id in self._anchored

    # ─── Queries ────────────────────────────────────────────

    def get_evolved_scores(self) -> dict[str, float]:
        """Get current importance scores after all evolution factors."""
        return dict(self._importance_overrides)

    def get_access_counts(self) -> dict[str, int]:
        """Get access counts for all tracked documents."""
        return dict(self._access_counts)

    def get_most_accessed(self, top_n: int = 10) -> list[tuple[str, int]]:
        """Get the most frequently accessed memories."""
        sorted_items = sorted(
            self._access_counts.items(), key=lambda x: x[1], reverse=True
        )
        return sorted_items[:top_n]

    # ─── Cycle ──────────────────────────────────────────────

    def run_evolution_cycle(self, memories: list[dict]) -> dict:
        """
        Execute one full evolution cycle: decay + anchor check.

        Returns:
            Summary of the cycle including stats.
        """
        decayed = self.decay(memories)
        self._total_cycles += 1
        self._save_state()

        # Calculate stats
        anchored_count = len(self._anchored)
        total_accesses = sum(self._access_counts.values())
        avg_importance = 0.0
        if decayed:
            avg_importance = sum(m.get("importance", 0) for m in decayed) / len(decayed)

        summary = {
            "cycle_number": self._total_cycles,
            "memories_processed": len(decayed),
            "anchored_count": anchored_count,
            "total_accesses": total_accesses,
            "avg_importance": round(avg_importance, 4),
            "last_decay": self._last_decay.isoformat() if self._last_decay else None,
        }
        logger.info(f"Evolution cycle #{self._total_cycles}: {summary}")
        return summary

    def get_stats(self) -> dict:
        """Get memory evolution statistics."""
        return {
            "total_cycles": self._total_cycles,
            "tracked_documents": len(self._importance_overrides),
            "anchored_count": len(self._anchored),
            "total_accesses": sum(self._access_counts.values()),
            "last_decay": self._last_decay.isoformat() if self._last_decay else None,
        }

    # ─── Persistence ────────────────────────────────────────

    def _save_state(self) -> None:
        """Persist evolution state to disk."""
        state = {
            "access_counts": self._access_counts,
            "anchored": list(self._anchored),
            "importance_overrides": self._importance_overrides,
            "last_decay": self._last_decay.isoformat() if self._last_decay else None,
            "total_cycles": self._total_cycles,
        }
        try:
            os.makedirs(os.path.dirname(self._state_file), exist_ok=True)
            with open(self._state_file, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save evolution state: {e}")

    def _load_state(self) -> None:
        """Load evolution state from disk."""
        if not os.path.exists(self._state_file):
            return
        try:
            with open(self._state_file, "r", encoding="utf-8") as f:
                state = json.load(f)
            self._access_counts = state.get("access_counts", {})
            self._anchored = set(state.get("anchored", []))
            self._importance_overrides = state.get("importance_overrides", {})
            self._total_cycles = state.get("total_cycles", 0)
            ld = state.get("last_decay")
            if ld:
                self._last_decay = datetime.fromisoformat(ld)
            logger.debug(f"Loaded evolution state: {len(self._access_counts)} tracked docs")
        except Exception as e:
            logger.error(f"Failed to load evolution state: {e}")
