"""
MemoryCompressor — Summarizes and merges related memories.

Over time, memories accumulate. The compressor periodically:
  - Groups related memories by topic/tags
  - Generates AI-condensed summaries
  - Replaces verbose entries with compressed knowledge
  - Implements memory decay for old, low-value entries
"""

from __future__ import annotations

import math
import logging
from datetime import datetime, timezone
from collections import defaultdict

from app.memory.schemas import MemoryDocument, MemoryMetadata

logger = logging.getLogger("agent.memory.compression")

# ── Supported decay models ───────────────────────────────────────
# Each model takes (importance, decay_rate, age_days) → decayed_importance
#
# 1. exponential: importance * exp(-rate * days)
#    - Preserves relative ordering at ALL ages
#    - Converges toward 0 but never reaches it
#    - Best for long-lived systems
#
# 2. linear: importance - rate * days
#    - Simple but collapses to floor quickly
#    - Loses relative ordering when both values hit floor
#    - Kept for backward compatibility
#
# 3. logarithmic: importance / (1 + rate * ln(1 + days))
#    - Slow initial decay, faster over long periods
#    - Good for memories that should stay relevant for weeks
#    - Preserves ordering

DECAY_MODELS = {
    "exponential": lambda imp, rate, days: imp * math.exp(-rate * days),
    "linear": lambda imp, rate, days: imp - (rate * days),
    "logarithmic": lambda imp, rate, days: imp / (1.0 + rate * math.log1p(days)),
}

DEFAULT_DECAY_MODEL = "exponential"


class MemoryCompressor:
    """
    Compresses and consolidates accumulated memories.

    Strategies:
      1. Tag-based grouping → merged summaries
      2. Importance-based pruning → remove low-value old memories
      3. Decay scoring → reduce importance of old, rarely-accessed memories
    """

    def __init__(
        self,
        decay_rate: float = 0.05,
        decay_model: str = DEFAULT_DECAY_MODEL,
        importance_floor: float = 1e-9,
    ):
        self.decay_rate = decay_rate  # importance loss rate (interpretation depends on model)
        self.decay_model = decay_model
        self.importance_floor = importance_floor
        self._decay_fn = DECAY_MODELS.get(decay_model, DECAY_MODELS[DEFAULT_DECAY_MODEL])

    def group_by_tags(self, documents: list[dict]) -> dict[str, list[dict]]:
        """Group documents by their primary tag."""
        groups: dict[str, list[dict]] = defaultdict(list)
        for doc in documents:
            tags = doc.get("tags", [])
            primary = tags[0] if tags else "general"
            groups[primary].append(doc)
        return dict(groups)

    def identify_compressible(
        self, documents: list[dict], min_group_size: int = 5
    ) -> list[dict]:
        """Find groups of documents that should be compressed."""
        groups = self.group_by_tags(documents)
        compressible = []
        for tag, docs in groups.items():
            if len(docs) >= min_group_size:
                compressible.append({
                    "tag": tag,
                    "count": len(docs),
                    "doc_ids": [d.get("id", "") for d in docs],
                    "avg_importance": sum(d.get("importance", 0.5) for d in docs) / len(docs),
                })
        return compressible

    def apply_decay(self, documents: list[dict]) -> list[dict]:
        """
        Apply time-based importance decay to documents.

        Old, rarely-accessed memories lose importance over time.
        Returns updated documents with decayed importance scores.

        The default model is exponential decay which preserves relative
        ordering at all ages:
            decayed = importance × e^(-rate × age_days)

        A configurable importance floor prevents values from reaching
        absolute zero, but is set low enough (0.01) that relative
        rankings are preserved even for very old documents.
        """
        now = datetime.now(timezone.utc)
        updated = []
        for doc in documents:
            ts_str = doc.get("timestamp", "")
            importance = doc.get("importance", 0.5)

            try:
                ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                age_days = max(0.0, (now - ts).total_seconds() / 86400)
                raw_decayed = self._decay_fn(importance, self.decay_rate, age_days)
                decayed = max(self.importance_floor, raw_decayed)
                doc["importance"] = round(decayed, 12)
            except (ValueError, TypeError):
                pass

            updated.append(doc)

        return updated

    def generate_summary_prompt(self, tag: str, documents: list[dict]) -> str:
        """
        Generate a prompt for the LLM to compress multiple memories.

        Returns a prompt string that can be sent to the LLM.
        """
        snippets = []
        for doc in documents[:10]:
            title = doc.get("title", "Untitled")
            snippets.append(f"- {title}")

        return f"""You are a knowledge compression system. Summarize the following {len(documents)} related memories about "{tag}" into a single concise knowledge document.

Memories:
{chr(10).join(snippets)}

Create a condensed summary that:
1. Captures the key facts and insights
2. Removes redundant information
3. Is 3-5 sentences maximum
4. Preserves the most important details

Condensed Summary:"""

    def create_compressed_document(
        self, tag: str, summary: str, source_ids: list[str]
    ) -> MemoryDocument:
        """Create a new compressed memory document from a summary."""
        return MemoryDocument(
            title=f"Compressed Knowledge: {tag}",
            query=f"Consolidated knowledge about {tag}",
            response=summary,
            insights=[f"Compressed from {len(source_ids)} memories"],
            metadata=MemoryMetadata(
                topic=tag.lower(),
                tags=[tag, "compressed", "summary"],
                importance_score=0.8,  # Compressed knowledge is high value
                memory_type="semantic",
            ),
            related_ids=source_ids,
        )

    def get_decay_stats(self, documents: list[dict]) -> dict:
        """Get statistics about memory decay."""
        if not documents:
            return {"total": 0}

        importances = [d.get("importance", 0.5) for d in documents]
        return {
            "total": len(documents),
            "avg_importance": round(sum(importances) / len(importances), 3),
            "min_importance": round(min(importances), 3),
            "max_importance": round(max(importances), 3),
            "below_threshold": sum(1 for i in importances if i < 0.2),
        }
