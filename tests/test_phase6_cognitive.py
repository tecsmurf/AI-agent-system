"""
Tests for Phase 6 — Cognitive Optimization & Meta-Learning.

Tests cover all 7 cognitive modules:
  - Memory Evolution (5 tests)
  - Failure Analysis (5 tests)
  - Strategy Optimizer (5 tests)
  - Knowledge Graph (6 tests)
  - Reflection Analytics (4 tests)
  - Autonomous Reflection (3 tests)
  - Meta-Learning Agent (2 tests)
"""

import os
import sys
import json
import tempfile
import pytest
from datetime import datetime, timezone, timedelta

# Ensure project root is on the path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# ═══════════════════════════════════════════════════════════════════
# Memory Evolution Tests
# ═══════════════════════════════════════════════════════════════════

class TestMemoryEvolution:
    """Tests for dynamic memory importance scoring."""

    def _make_evo(self, tmp_path):
        from app.cognitive.memory_evolution import MemoryEvolution
        return MemoryEvolution(state_file=str(tmp_path / "evo_state.json"))

    def test_decay_reduces_importance(self, tmp_path):
        """Time-based decay should reduce importance scores."""
        evo = self._make_evo(tmp_path)
        old_time = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
        memories = [
            {"doc_id": "m1", "importance": 1.0, "timestamp": old_time},
            {"doc_id": "m2", "importance": 0.8, "timestamp": old_time},
        ]
        decayed = evo.decay(memories, rate=0.05)
        assert decayed[0]["importance"] < 1.0
        assert decayed[1]["importance"] < 0.8

    def test_anchor_prevents_decay(self, tmp_path):
        """Anchored memories should not decay."""
        evo = self._make_evo(tmp_path)
        evo.anchor("m1")
        old_time = (datetime.now(timezone.utc) - timedelta(days=100)).isoformat()
        memories = [{"doc_id": "m1", "importance": 1.0, "timestamp": old_time}]
        decayed = evo.decay(memories, rate=0.1)
        assert decayed[0]["importance"] == 1.0

    def test_reinforce_increases_importance(self, tmp_path):
        """Reinforcing a memory should increase its importance."""
        evo = self._make_evo(tmp_path)
        count = evo.reinforce("m1", boost=0.2)
        assert count == 1
        scores = evo.get_evolved_scores()
        assert scores["m1"] > 0.5  # default starts at 0.5

    def test_reinforce_caps_at_one(self, tmp_path):
        """Importance should never exceed 1.0."""
        evo = self._make_evo(tmp_path)
        for _ in range(20):
            evo.reinforce("m1", boost=0.2)
        scores = evo.get_evolved_scores()
        assert scores["m1"] <= 1.0

    def test_evolution_cycle_returns_stats(self, tmp_path):
        """Running an evolution cycle should return a summary dict."""
        evo = self._make_evo(tmp_path)
        now = datetime.now(timezone.utc).isoformat()
        memories = [{"doc_id": "m1", "importance": 0.8, "timestamp": now}]
        summary = evo.run_evolution_cycle(memories)
        assert "cycle_number" in summary
        assert summary["cycle_number"] == 1
        assert summary["memories_processed"] == 1


# ═══════════════════════════════════════════════════════════════════
# Failure Analysis Tests
# ═══════════════════════════════════════════════════════════════════

class TestFailureAnalysis:
    """Tests for failure tracking and pattern detection."""

    def _make_analyzer(self, tmp_path):
        from app.cognitive.failure_analysis import FailureAnalyzer
        return FailureAnalyzer(log_file=str(tmp_path / "failures.json"))

    def test_record_failure(self, tmp_path):
        """Recording a failure should increase the count."""
        fa = self._make_analyzer(tmp_path)
        fa.record_from_params(
            query="test query", tool_used="search",
            error_type="empty_result", confidence=0.3,
        )
        stats = fa.get_stats()
        assert stats["total_failures"] == 1

    def test_pattern_detection(self, tmp_path):
        """Repeated failures should be detected as a pattern."""
        fa = self._make_analyzer(tmp_path)
        for _ in range(3):
            fa.record_from_params(
                query="math question", tool_used="search",
                error_type="validation_fail", confidence=0.5,
            )
        patterns = fa.get_patterns()
        assert len(patterns) >= 1
        assert patterns[0]["tool"] == "search"
        assert patterns[0]["occurrences"] == 3

    def test_recovery_suggestions(self, tmp_path):
        """Should suggest recovery strategies from past successes."""
        fa = self._make_analyzer(tmp_path)
        fa.record_from_params(
            query="calculate something", tool_used="search",
            error_type="tool_failure", recovered=True,
            recovery_action="switch_tool",
        )
        suggestions = fa.get_recovery_suggestions("calculate math", "search")
        assert "switch_tool" in suggestions

    def test_hallucination_rate(self, tmp_path):
        """Should correctly calculate hallucination rate."""
        fa = self._make_analyzer(tmp_path)
        fa.record_from_params(query="q1", tool_used="answer", error_type="hallucination")
        fa.record_from_params(query="q2", tool_used="search", error_type="empty_result")
        assert fa.get_hallucination_rate() == 0.5

    def test_tool_reliability(self, tmp_path):
        """Should track recovery rate per tool."""
        fa = self._make_analyzer(tmp_path)
        fa.record_from_params(query="q1", tool_used="search", error_type="empty_result", recovered=True)
        fa.record_from_params(query="q2", tool_used="search", error_type="empty_result", recovered=False)
        reliability = fa.get_tool_reliability()
        assert reliability["search"] == 0.5


# ═══════════════════════════════════════════════════════════════════
# Strategy Optimizer Tests
# ═══════════════════════════════════════════════════════════════════

class TestStrategyOptimizer:
    """Tests for strategy learning and recommendations."""

    def _make_optimizer(self, tmp_path):
        from app.cognitive.strategy_optimizer import StrategyOptimizer
        return StrategyOptimizer(log_file=str(tmp_path / "strategy.json"))

    def test_record_outcome(self, tmp_path):
        """Recording an outcome should increase the count."""
        so = self._make_optimizer(tmp_path)
        so.record_from_params(
            query="what is python", tool_used="search",
            confidence=0.9, quality_score=0.8,
        )
        stats = so.get_stats()
        assert stats["total_records"] == 1

    def test_classify_query_type(self, tmp_path):
        """Should classify queries by type."""
        so = self._make_optimizer(tmp_path)
        assert so.classify_query_type("what is machine learning") == "factual"
        assert so.classify_query_type("write a Python function") == "code"
        assert so.classify_query_type("calculate 5 + 3") == "math"
        assert so.classify_query_type("compare X vs Y") == "analysis"

    def test_recommend_tool(self, tmp_path):
        """Should recommend the best tool for a query type."""
        so = self._make_optimizer(tmp_path)
        # Record some outcomes
        for _ in range(3):
            so.record_from_params(
                query="what is AI", tool_used="search",
                confidence=0.9, quality_score=0.9,
            )
        so.record_from_params(
            query="what is ML", tool_used="answer",
            confidence=0.7, quality_score=0.5,
        )
        rec = so.recommend_tool("what is deep learning")
        assert rec is not None
        assert rec[0] == "search"  # search had higher quality for factual

    def test_performance_matrix(self, tmp_path):
        """Should build a performance matrix."""
        so = self._make_optimizer(tmp_path)
        so.record_from_params(query="what is X", tool_used="search", confidence=0.9, quality_score=0.8)
        so.record_from_params(query="calculate 5+3", tool_used="calculate", confidence=0.95, quality_score=0.95)
        matrix = so.get_performance_matrix()
        assert "factual" in matrix
        assert "math" in matrix

    def test_recommend_persona(self, tmp_path):
        """Should recommend best persona for a query type."""
        so = self._make_optimizer(tmp_path)
        so.record_from_params(
            query="write a function", tool_used="answer",
            confidence=0.8, quality_score=0.9, persona="coder",
        )
        so.record_from_params(
            query="code a class", tool_used="answer",
            confidence=0.6, quality_score=0.4, persona="default",
        )
        rec = so.recommend_persona("implement a function")
        assert rec == "coder"


# ═══════════════════════════════════════════════════════════════════
# Knowledge Graph Tests
# ═══════════════════════════════════════════════════════════════════

class TestKnowledgeGraph:
    """Tests for semantic concept graph."""

    def _make_graph(self, tmp_path):
        from app.cognitive.knowledge_graph import KnowledgeGraph
        return KnowledgeGraph(graph_file=str(tmp_path / "kg.json"))

    def test_add_concept(self, tmp_path):
        """Should add and retrieve concepts."""
        kg = self._make_graph(tmp_path)
        kg.add_concept("machine learning", "A subset of AI")
        node = kg.get_concept("machine learning")
        assert node is not None
        assert node.concept == "machine learning"
        assert node.frequency == 1

    def test_add_concept_increments_frequency(self, tmp_path):
        """Adding the same concept again should increment frequency."""
        kg = self._make_graph(tmp_path)
        kg.add_concept("python")
        kg.add_concept("python")
        node = kg.get_concept("python")
        assert node.frequency == 2

    def test_add_relationship(self, tmp_path):
        """Should create edges between concepts."""
        kg = self._make_graph(tmp_path)
        kg.add_relationship("machine learning", "artificial intelligence", "part_of")
        stats = kg.get_stats()
        assert stats["total_relationships"] >= 1

    def test_bfs_traversal(self, tmp_path):
        """BFS should find related concepts."""
        kg = self._make_graph(tmp_path)
        kg.add_concept("ai")
        kg.add_concept("ml")
        kg.add_concept("deep learning")
        kg.add_relationship("ai", "ml", "related_to")
        kg.add_relationship("ml", "deep learning", "related_to")
        related = kg.get_related("ai", depth=2)
        concept_names = [n.concept for n in related]
        assert "ml" in concept_names
        assert "deep learning" in concept_names

    def test_extract_concepts(self, tmp_path):
        """Should extract meaningful concepts from text."""
        kg = self._make_graph(tmp_path)
        concepts = kg.extract_concepts("What is machine learning and neural networks?")
        assert len(concepts) > 0
        # Should contain meaningful multi-word or single-word concepts
        concept_text = " ".join(concepts)
        assert "machine" in concept_text or "learning" in concept_text or "neural" in concept_text

    def test_mermaid_export(self, tmp_path):
        """Should export a valid Mermaid diagram string."""
        kg = self._make_graph(tmp_path)
        kg.add_concept("python")
        kg.add_concept("programming")
        kg.add_relationship("python", "programming", "part_of")
        mermaid = kg.export_mermaid()
        assert "graph LR" in mermaid
        assert "python" in mermaid


# ═══════════════════════════════════════════════════════════════════
# Reflection Analytics Tests
# ═══════════════════════════════════════════════════════════════════

class TestReflectionAnalytics:
    """Tests for reflection quality tracking."""

    def _make_analytics(self, tmp_path):
        from app.cognitive.reflection_analytics import ReflectionAnalytics
        return ReflectionAnalytics(log_file=str(tmp_path / "ref.json"))

    def test_record_and_query(self, tmp_path):
        """Should record and retrieve reflection data."""
        ra = self._make_analytics(tmp_path)
        ra.record_reflection(
            query="test", tool="search", quality_score=0.8,
            action="accept", success=True,
        )
        stats = ra.get_stats()
        assert stats["total_reflections"] == 1

    def test_quality_trend(self, tmp_path):
        """Should track quality scores over time."""
        ra = self._make_analytics(tmp_path)
        for score in [0.6, 0.7, 0.8, 0.9]:
            ra.record_reflection(
                query="test", tool="search", quality_score=score,
                action="accept", success=True,
            )
        trend = ra.get_reflection_quality_trend()
        assert len(trend) == 4
        assert trend[-1] > trend[0]  # quality improved

    def test_retry_effectiveness(self, tmp_path):
        """Should calculate retry effectiveness."""
        ra = self._make_analytics(tmp_path)
        ra.record_reflection(
            query="q1", tool="search", quality_score=0.8,
            action="retry", success=True, was_retry=True, retry_improved=True,
        )
        ra.record_reflection(
            query="q2", tool="search", quality_score=0.3,
            action="retry", success=False, was_retry=True, retry_improved=False,
        )
        eff = ra.get_retry_effectiveness()
        assert eff == 0.5

    def test_tool_reflection_scores(self, tmp_path):
        """Should compute average reflection quality per tool."""
        ra = self._make_analytics(tmp_path)
        ra.record_reflection(query="q1", tool="search", quality_score=0.8, action="accept", success=True)
        ra.record_reflection(query="q2", tool="search", quality_score=0.6, action="accept", success=True)
        ra.record_reflection(query="q3", tool="answer", quality_score=0.9, action="accept", success=True)
        scores = ra.get_tool_reflection_scores()
        assert scores["search"] == 0.7
        assert scores["answer"] == 0.9


# ═══════════════════════════════════════════════════════════════════
# Autonomous Reflection Tests
# ═══════════════════════════════════════════════════════════════════

class TestAutonomousReflection:
    """Tests for periodic self-review."""

    def _make_reflector(self, tmp_path):
        from app.cognitive.failure_analysis import FailureAnalyzer
        from app.cognitive.strategy_optimizer import StrategyOptimizer
        from app.cognitive.reflection_analytics import ReflectionAnalytics
        from app.cognitive.autonomous_reflection import AutonomousReflector

        fa = FailureAnalyzer(log_file=str(tmp_path / "fa.json"))
        so = StrategyOptimizer(log_file=str(tmp_path / "so.json"))
        ra = ReflectionAnalytics(log_file=str(tmp_path / "ra.json"))
        return AutonomousReflector(
            failure_analyzer=fa,
            strategy_optimizer=so,
            reflection_analytics=ra,
            reviews_file=str(tmp_path / "reviews.json"),
        )

    def test_self_review_returns_dict(self, tmp_path):
        """Self-review should return a structured review dict."""
        reflector = self._make_reflector(tmp_path)
        review = reflector.run_self_review()
        assert "timestamp" in review
        assert "findings" in review
        assert "weak_areas" in review
        assert "recommendations" in review

    def test_review_history(self, tmp_path):
        """Should accumulate review history."""
        reflector = self._make_reflector(tmp_path)
        reflector.run_self_review()
        reflector.run_self_review()
        history = reflector.get_review_history()
        assert len(history) == 2

    def test_identify_weak_areas(self, tmp_path):
        """Should identify weak areas (returns a list, possibly empty)."""
        reflector = self._make_reflector(tmp_path)
        weak = reflector.identify_weak_areas()
        assert isinstance(weak, list)


# ═══════════════════════════════════════════════════════════════════
# Meta-Learning Agent Tests
# ═══════════════════════════════════════════════════════════════════

class TestMetaLearningAgent:
    """Tests for the supervisor orchestrator."""

    def _make_meta(self, tmp_path):
        from app.cognitive.memory_evolution import MemoryEvolution
        from app.cognitive.failure_analysis import FailureAnalyzer
        from app.cognitive.strategy_optimizer import StrategyOptimizer
        from app.cognitive.knowledge_graph import KnowledgeGraph
        from app.cognitive.reflection_analytics import ReflectionAnalytics
        from app.cognitive.autonomous_reflection import AutonomousReflector
        from app.cognitive.meta_agent import MetaLearningAgent

        me = MemoryEvolution(state_file=str(tmp_path / "evo.json"))
        fa = FailureAnalyzer(log_file=str(tmp_path / "fa.json"))
        so = StrategyOptimizer(log_file=str(tmp_path / "so.json"))
        kg = KnowledgeGraph(graph_file=str(tmp_path / "kg.json"))
        ra = ReflectionAnalytics(log_file=str(tmp_path / "ra.json"))
        ar = AutonomousReflector(
            failure_analyzer=fa, strategy_optimizer=so,
            reflection_analytics=ra,
            reviews_file=str(tmp_path / "reviews.json"),
        )
        return MetaLearningAgent(
            memory_evolution=me, failure_analyzer=fa,
            strategy_optimizer=so, knowledge_graph=kg,
            reflection_analytics=ra, autonomous_reflector=ar,
        )

    def test_optimization_cycle(self, tmp_path):
        """Running an optimization cycle should complete without errors."""
        meta = self._make_meta(tmp_path)
        result = meta.run_optimization_cycle()
        assert result["cycle"] == 1
        assert "steps" in result
        assert len(result["steps"]) >= 5  # All 6 subsystems attempted

    def test_cognitive_health(self, tmp_path):
        """Should return a health dashboard dict."""
        meta = self._make_meta(tmp_path)
        health = meta.get_cognitive_health()
        assert "overall_status" in health
        assert "subsystems" in health
        assert len(health["subsystems"]) == 5  # 5 subsystem sections
