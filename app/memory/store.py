"""
StructuredMemory — Rich, queryable memory system with session awareness.

Replaces the flat {query: result} JSON with structured entries that include
timestamps, tool metadata, reasoning steps, confidence scores, and session IDs.
"""

from __future__ import annotations

import json
import os
import logging
from datetime import datetime, timezone
from typing import Optional

from app.config import MEMORY_DIR, LEGACY_MEMORY_PATH
from app.models import MemoryEntry

logger = logging.getLogger("agent.memory")

MEMORY_FILE = os.path.join(MEMORY_DIR, "interactions.json")


class StructuredMemory:
    """
    Persistent structured memory for the agent.

    Stores rich interaction records with metadata, supports
    retrieval by query, session, keyword search, and can
    migrate data from the legacy flat format.
    """

    def __init__(self, filepath: str = MEMORY_FILE):
        self.filepath = filepath
        self._entries: list[MemoryEntry] = []
        self._load()

    # ─── Persistence ────────────────────────────────────────────

    def _load(self) -> None:
        """Load entries from disk."""
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._entries = [MemoryEntry(**item) for item in data]
                logger.info(f"Loaded {len(self._entries)} memory entries")
            except (json.JSONDecodeError, Exception) as e:
                logger.error(f"Failed to load memory: {e}")
                self._entries = []
        else:
            self._entries = []

    def _save(self) -> None:
        """Persist entries to disk."""
        os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(
                [entry.model_dump(mode="json") for entry in self._entries],
                f,
                indent=2,
                default=str,
            )

    # ─── Core Operations ───────────────────────────────────────

    def store(self, entry: MemoryEntry) -> None:
        """Store a new memory entry."""
        self._entries.append(entry)
        self._save()
        logger.info(
            f"Stored memory: query='{entry.query[:50]}' tool={entry.tool_used}"
        )

    def retrieve_latest(self, limit: int = 5) -> list[MemoryEntry]:
        """Get the most recent entries."""
        return self._entries[-limit:]

    def get_session_history(self, session_id: str) -> list[MemoryEntry]:
        """Get all entries for a specific session."""
        return [e for e in self._entries if e.session_id == session_id]

    def search(self, keyword: str) -> list[MemoryEntry]:
        """Search entries by keyword in query or response."""
        keyword_lower = keyword.lower()
        return [
            e
            for e in self._entries
            if keyword_lower in e.query.lower()
            or keyword_lower in e.response.lower()
        ]

    def find_by_query(self, query: str) -> Optional[MemoryEntry]:
        """Find the most recent entry matching a query."""
        for entry in reversed(self._entries):
            if entry.query.lower() == query.lower():
                return entry
        return None

    def get_all(self) -> list[MemoryEntry]:
        """Get all entries."""
        return list(self._entries)

    def count(self) -> int:
        """Get total number of entries."""
        return len(self._entries)

    def clear(self) -> None:
        """Clear all entries."""
        self._entries = []
        self._save()
        logger.info("Memory cleared")

    # ─── Legacy Migration ──────────────────────────────────────

    def migrate_legacy(self, legacy_path: str = LEGACY_MEMORY_PATH) -> int:
        """
        Migrate entries from the old flat {query: result} format.

        Returns the number of entries migrated.
        """
        if not os.path.exists(legacy_path):
            logger.info("No legacy memory file found, skipping migration")
            return 0

        try:
            with open(legacy_path, "r", encoding="utf-8") as f:
                old_data = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError):
            # Try with different encoding
            try:
                with open(legacy_path, "r", encoding="utf-16") as f:
                    old_data = json.load(f)
            except Exception as e:
                logger.error(f"Failed to read legacy memory: {e}")
                return 0

        if not isinstance(old_data, dict):
            logger.warning("Legacy memory is not a dict, skipping")
            return 0

        migrated = 0
        for query, result in old_data.items():
            # Check if already migrated
            if not self.find_by_query(query):
                entry = MemoryEntry(
                    query=query,
                    response=str(result),
                    tool_used="legacy",
                    session_id="migrated",
                    metadata={"migrated_from": "legacy", "original_format": "flat"},
                )
                self._entries.append(entry)
                migrated += 1

        if migrated > 0:
            self._save()
            logger.info(f"Migrated {migrated} entries from legacy memory")

        return migrated

    def __len__(self) -> int:
        return len(self._entries)

    def __repr__(self) -> str:
        return f"StructuredMemory(entries={len(self._entries)})"
