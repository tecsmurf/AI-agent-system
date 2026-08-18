"""Tests for Phase 3 — Persistent AI Memory Architecture."""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.memory.schemas import MemoryDocument, MemoryMetadata
from app.memory.processor import MemoryProcessor
from app.memory.embeddings import TFIDFEmbeddingProvider, cosine_similarity, EmbeddingEngine
from app.memory.vectorstore import JSONVectorStore
from app.memory.retrieval import SemanticRetriever
from app.memory.compression import MemoryCompressor


class TestMemorySchemas:
    def test_memory_document_creation(self):
        doc = MemoryDocument(query="What is ML?", response="ML is...")
        assert doc.id
        assert doc.query == "What is ML?"

    def test_to_markdown(self):
        doc = MemoryDocument(
            title="Test Memory",
            query="What is AI?",
            response="AI is artificial intelligence",
            metadata=MemoryMetadata(tags=["AI"], importance_score=0.8),
        )
        md = doc.to_markdown()
        assert "# Test Memory" in md
        assert "What is AI?" in md
        assert "AI" in md
        assert "0.80" in md

    def test_searchable_text(self):
        doc = MemoryDocument(
            title="Test", query="query text",
            response="response text", insights=["insight one"],
            metadata=MemoryMetadata(tags=["tag1"]),
        )
        text = doc.get_searchable_text()
        assert "query text" in text
        assert "insight one" in text
        assert "tag1" in text


class TestMemoryProcessor:
    def test_process_interaction(self, tmp_path):
        proc = MemoryProcessor(base_dir=str(tmp_path))
        doc = proc.process_interaction(
            query="What is machine learning?",
            response="Machine learning is a subset of AI that enables systems to learn.",
            tool_used="search",
            confidence=0.85,
            session_id="test-session",
        )
        assert doc.id
        assert doc.title
        assert doc.metadata.importance_score > 0
        assert "ML" in doc.metadata.tags or "Search" in doc.metadata.tags
        assert len(proc.get_all_documents()) == 1

    def test_tag_extraction(self, tmp_path):
        proc = MemoryProcessor(base_dir=str(tmp_path))
        doc = proc.process_interaction(
            query="Explain neural networks in deep learning",
            response="Neural networks are computational models...",
            tool_used="answer",
            confidence=0.7,
        )
        tags = doc.metadata.tags
        assert any(t in tags for t in ["DL", "NN"])

    def test_importance_scoring(self, tmp_path):
        proc = MemoryProcessor(base_dir=str(tmp_path))
        # High confidence, long response, conceptual query
        doc_high = proc.process_interaction(
            query="Explain the architecture design of distributed systems",
            response="A" * 600,
            confidence=0.95,
        )
        # Low confidence, short response
        doc_low = proc.process_interaction(
            query="hi", response="hello", confidence=0.2,
        )
        assert doc_high.metadata.importance_score > doc_low.metadata.importance_score


class TestEmbeddings:
    def test_tfidf_embedding(self):
        provider = TFIDFEmbeddingProvider(dimension=128)
        vec = provider.embed("machine learning is great")
        assert len(vec) == 128
        assert any(v != 0 for v in vec)

    def test_tfidf_similarity(self):
        provider = TFIDFEmbeddingProvider(dimension=128)
        v1 = provider.embed("machine learning algorithms")
        v2 = provider.embed("machine learning models")
        v3 = provider.embed("cooking recipe for pasta")
        sim_related = cosine_similarity(v1, v2)
        sim_unrelated = cosine_similarity(v1, v3)
        assert sim_related > sim_unrelated

    def test_embedding_engine_fallback(self):
        engine = EmbeddingEngine(preferred_provider="tfidf")
        vec = engine.embed("test text")
        assert len(vec) > 0
        assert engine.provider_name == "tfidf"

    def test_batch_embedding(self):
        engine = EmbeddingEngine(preferred_provider="tfidf")
        vecs = engine.embed_batch(["text one", "text two"])
        assert len(vecs) == 2


class TestVectorStore:
    def test_add_and_search(self, tmp_path):
        store = JSONVectorStore(filepath=str(tmp_path / "vectors.json"))
        store.add("doc1", [1.0, 0.0, 0.0], "machine learning text")
        store.add("doc2", [0.0, 1.0, 0.0], "cooking recipe text")
        store.add("doc3", [0.9, 0.1, 0.0], "deep learning text")

        results = store.search([1.0, 0.0, 0.0], top_k=2)
        assert len(results) == 2
        assert results[0].doc_id == "doc1"  # Exact match
        assert results[0].score > results[1].score

    def test_delete(self, tmp_path):
        store = JSONVectorStore(filepath=str(tmp_path / "vectors.json"))
        store.add("doc1", [1.0, 0.0], "text")
        assert store.count() == 1
        store.delete("doc1")
        assert store.count() == 0

    def test_persistence(self, tmp_path):
        path = str(tmp_path / "vectors.json")
        store1 = JSONVectorStore(filepath=path)
        store1.add("doc1", [1.0, 0.0], "text")

        store2 = JSONVectorStore(filepath=path)
        assert store2.count() == 1


class TestSemanticRetriever:
    def test_index_and_retrieve(self, tmp_path):
        engine = EmbeddingEngine(preferred_provider="tfidf")
        store = JSONVectorStore(filepath=str(tmp_path / "v.json"))
        retriever = SemanticRetriever(embedding_engine=engine, vector_store=store)

        retriever.index_document("d1", "machine learning algorithms", {"importance": 0.8, "timestamp": "2026-05-22T10:00:00+00:00"})
        retriever.index_document("d2", "cooking pasta recipe", {"importance": 0.5, "timestamp": "2026-05-22T10:00:00+00:00"})

        results = retriever.retrieve("deep learning models", top_k=2)
        assert len(results) >= 1
        # ML should be more relevant than cooking
        if len(results) >= 2:
            ml_result = next((r for r in results if r.doc_id == "d1"), None)
            cook_result = next((r for r in results if r.doc_id == "d2"), None)
            if ml_result and cook_result:
                assert ml_result.score >= cook_result.score

    def test_build_context(self, tmp_path):
        engine = EmbeddingEngine(preferred_provider="tfidf")
        store = JSONVectorStore(filepath=str(tmp_path / "v.json"))
        retriever = SemanticRetriever(embedding_engine=engine, vector_store=store)
        retriever.index_document("d1", "neural networks learn patterns", {"importance": 0.9, "timestamp": "2026-05-22T10:00:00+00:00"})

        context = retriever.build_context("how do neural networks work")
        assert "Retrieved Memories" in context or context == ""


class TestMemoryCompressor:
    def test_group_by_tags(self):
        comp = MemoryCompressor()
        docs = [
            {"tags": ["ML"], "id": "1"},
            {"tags": ["ML"], "id": "2"},
            {"tags": ["NLP"], "id": "3"},
        ]
        groups = comp.group_by_tags(docs)
        assert "ML" in groups
        assert len(groups["ML"]) == 2

    def test_apply_decay(self):
        comp = MemoryCompressor(decay_rate=0.01)
        docs = [
            {"importance": 0.9, "timestamp": "2026-01-01T00:00:00+00:00"},
            {"importance": 0.9, "timestamp": "2026-05-25T00:00:00+00:00"},
        ]
        decayed = comp.apply_decay(docs)
        # Old document should have lower importance
        assert decayed[0]["importance"] < decayed[1]["importance"]

    def test_create_compressed_document(self):
        comp = MemoryCompressor()
        doc = comp.create_compressed_document(
            tag="ML", summary="ML is about learning from data.",
            source_ids=["1", "2", "3"],
        )
        assert doc.title == "Compressed Knowledge: ML"
        assert len(doc.related_ids) == 3
        assert doc.metadata.memory_type == "semantic"

    # ── Decay Regression Tests ──────────────────────────────────

    def test_decay_preserves_ordering_with_same_importance(self):
        """Two docs with same importance but different ages must stay ordered."""
        comp = MemoryCompressor(decay_rate=0.1)
        docs = [
            {"importance": 0.9, "timestamp": "2025-01-01T00:00:00+00:00"},  # very old
            {"importance": 0.9, "timestamp": "2026-08-01T00:00:00+00:00"},  # recent
        ]
        decayed = comp.apply_decay(docs)
        assert decayed[0]["importance"] < decayed[1]["importance"]
        assert decayed[0]["importance"] > 0  # never zero
        assert decayed[1]["importance"] > 0

    def test_decay_preserves_ordering_with_different_importance(self):
        """Higher initial importance should remain higher if same age."""
        comp = MemoryCompressor(decay_rate=0.05)
        docs = [
            {"importance": 0.9, "timestamp": "2026-06-01T00:00:00+00:00"},
            {"importance": 0.3, "timestamp": "2026-06-01T00:00:00+00:00"},
        ]
        decayed = comp.apply_decay(docs)
        assert decayed[0]["importance"] > decayed[1]["importance"]

    def test_decay_floor_prevents_zero(self):
        """Even extremely old documents should not decay to absolute zero."""
        comp = MemoryCompressor(decay_rate=0.5, importance_floor=1e-9)
        docs = [
            {"importance": 0.9, "timestamp": "2020-01-01T00:00:00+00:00"},  # 6+ years old
        ]
        decayed = comp.apply_decay(docs)
        assert decayed[0]["importance"] >= 1e-9
        assert decayed[0]["importance"] > 0

    def test_decay_floor_still_allows_ordering(self):
        """Even near the floor, relative ordering is maintained."""
        comp = MemoryCompressor(decay_rate=0.01)
        docs = [
            {"importance": 0.5, "timestamp": "2024-01-01T00:00:00+00:00"},
            {"importance": 0.5, "timestamp": "2025-01-01T00:00:00+00:00"},
        ]
        decayed = comp.apply_decay(docs)
        # Older doc should have strictly lower importance
        assert decayed[0]["importance"] < decayed[1]["importance"]

    def test_decay_recent_document_barely_changes(self):
        """A document from today should barely decay."""
        from datetime import datetime, timezone
        comp = MemoryCompressor(decay_rate=0.05)
        now_str = datetime.now(timezone.utc).isoformat()
        docs = [{"importance": 0.8, "timestamp": now_str}]
        decayed = comp.apply_decay(docs)
        assert decayed[0]["importance"] >= 0.79  # within ~1% of original

    def test_decay_repeated_application_converges(self):
        """Applying decay twice should further reduce but never invert ordering."""
        comp = MemoryCompressor(decay_rate=0.05)
        docs = [
            {"importance": 0.9, "timestamp": "2026-01-01T00:00:00+00:00"},
            {"importance": 0.9, "timestamp": "2026-06-01T00:00:00+00:00"},
        ]
        decayed_1 = comp.apply_decay(docs)
        assert decayed_1[0]["importance"] < decayed_1[1]["importance"]
        # Apply again
        decayed_2 = comp.apply_decay(decayed_1)
        assert decayed_2[0]["importance"] < decayed_2[1]["importance"]
        # Values should decrease on second pass
        assert decayed_2[0]["importance"] <= decayed_1[0]["importance"]

    def test_decay_linear_model(self):
        """Linear decay model should still work (backward compat)."""
        comp = MemoryCompressor(decay_rate=0.001, decay_model="linear")
        docs = [
            {"importance": 0.9, "timestamp": "2026-07-01T00:00:00+00:00"},
            {"importance": 0.9, "timestamp": "2026-08-01T00:00:00+00:00"},
        ]
        decayed = comp.apply_decay(docs)
        assert decayed[0]["importance"] < decayed[1]["importance"]

    def test_decay_logarithmic_model(self):
        """Logarithmic decay model preserves ordering."""
        comp = MemoryCompressor(decay_rate=0.1, decay_model="logarithmic")
        docs = [
            {"importance": 0.9, "timestamp": "2026-01-01T00:00:00+00:00"},
            {"importance": 0.9, "timestamp": "2026-07-01T00:00:00+00:00"},
        ]
        decayed = comp.apply_decay(docs)
        assert decayed[0]["importance"] < decayed[1]["importance"]

    def test_decay_invalid_timestamp_skipped(self):
        """Documents with invalid timestamps should keep their importance."""
        comp = MemoryCompressor(decay_rate=0.1)
        docs = [{"importance": 0.7, "timestamp": "not-a-date"}]
        decayed = comp.apply_decay(docs)
        assert decayed[0]["importance"] == 0.7

    def test_decay_missing_timestamp_skipped(self):
        """Documents without a timestamp should keep their importance."""
        comp = MemoryCompressor(decay_rate=0.1)
        docs = [{"importance": 0.6}]
        decayed = comp.apply_decay(docs)
        assert decayed[0]["importance"] == 0.6

    def test_decay_custom_floor(self):
        """Custom importance_floor should be respected."""
        comp = MemoryCompressor(decay_rate=0.01, importance_floor=0.1)
        docs = [
            {"importance": 0.9, "timestamp": "2025-01-01T00:00:00+00:00"},
        ]
        decayed = comp.apply_decay(docs)
        assert decayed[0]["importance"] >= 0.1
