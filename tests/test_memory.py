"""
Tests for the StructuredMemory system.
"""

import sys
import os
import json
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.memory.store import StructuredMemory
from app.models import MemoryEntry


class TestStructuredMemory:
    """Test suite for the StructuredMemory store."""

    def _create_memory(self, tmp_path) -> StructuredMemory:
        filepath = os.path.join(str(tmp_path), "test_memory.json")
        return StructuredMemory(filepath=filepath)

    def test_store_and_retrieve(self, tmp_path):
        memory = self._create_memory(tmp_path)

        entry = MemoryEntry(
            query="What is AI?",
            response="AI is artificial intelligence.",
            tool_used="search",
            session_id="test-session",
            confidence=0.9,
        )
        memory.store(entry)

        assert memory.count() == 1
        latest = memory.retrieve_latest(1)
        assert len(latest) == 1
        assert latest[0].query == "What is AI?"

    def test_search_by_keyword(self, tmp_path):
        memory = self._create_memory(tmp_path)

        memory.store(MemoryEntry(query="machine learning", response="ML is...", tool_used="search"))
        memory.store(MemoryEntry(query="deep learning", response="DL is...", tool_used="search"))
        memory.store(MemoryEntry(query="cooking recipes", response="Pasta...", tool_used="answer"))

        results = memory.search("learning")
        assert len(results) == 2

    def test_session_history(self, tmp_path):
        memory = self._create_memory(tmp_path)

        memory.store(MemoryEntry(query="q1", response="r1", session_id="s1"))
        memory.store(MemoryEntry(query="q2", response="r2", session_id="s2"))
        memory.store(MemoryEntry(query="q3", response="r3", session_id="s1"))

        s1_history = memory.get_session_history("s1")
        assert len(s1_history) == 2

    def test_find_by_query(self, tmp_path):
        memory = self._create_memory(tmp_path)

        memory.store(MemoryEntry(query="What is Python?", response="Programming language"))
        result = memory.find_by_query("What is Python?")
        assert result is not None
        assert result.response == "Programming language"

        result = memory.find_by_query("nonexistent")
        assert result is None

    def test_persistence(self, tmp_path):
        filepath = os.path.join(str(tmp_path), "persist_test.json")

        # Store
        memory1 = StructuredMemory(filepath=filepath)
        memory1.store(MemoryEntry(query="test", response="data"))
        assert memory1.count() == 1

        # Reload
        memory2 = StructuredMemory(filepath=filepath)
        assert memory2.count() == 1
        assert memory2.retrieve_latest(1)[0].query == "test"

    def test_legacy_migration(self, tmp_path):
        # Create a legacy memory file
        legacy_path = os.path.join(str(tmp_path), "legacy.json")
        with open(legacy_path, "w") as f:
            json.dump({"old query": "old result", "another": "data"}, f)

        memory = self._create_memory(tmp_path)
        migrated = memory.migrate_legacy(legacy_path)
        assert migrated == 2
        assert memory.count() == 2

        # Verify content
        result = memory.find_by_query("old query")
        assert result is not None
        assert result.response == "old result"
        assert result.tool_used == "legacy"

    def test_clear(self, tmp_path):
        memory = self._create_memory(tmp_path)
        memory.store(MemoryEntry(query="test", response="data"))
        assert memory.count() == 1

        memory.clear()
        assert memory.count() == 0
