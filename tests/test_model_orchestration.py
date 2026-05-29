"""
Tests for the Intelligent Model Orchestration System.

Covers:
  - Model discovery (Ollama scan, cloud detection)
  - Capability engine (profiling, scoring, ranking)
  - Hardware analyzer (profile, recommendations)
  - Fallback router (chains, health, circuit breaker)
  - Model orchestrator (assignment, override, status)
"""

import os
import time
import unittest
from unittest.mock import patch, MagicMock

from app.model_orchestration.discovery import (
    DiscoveredModel, DiscoveryResult,
    _detect_family, _parse_param_count, _estimate_context, _extract_tags,
    scan_cloud_providers,
)
from app.model_orchestration.capability_engine import (
    CapabilityEngine, ModelCapabilityProfile, KNOWN_PROFILES,
)
from app.model_orchestration.hardware_analyzer import (
    HardwareAnalyzer, HardwareProfile,
)
from app.model_orchestration.fallback_router import (
    FallbackRouter, ProviderHealth,
)


# ─── Helpers ────────────────────────────────────────────────

def _make_model(name="testmodel", provider="ollama", runtime="local",
                size_gb=7.0, family="llama", tags=None, ctx=4096) -> DiscoveredModel:
    """Create a test DiscoveredModel."""
    return DiscoveredModel(
        name=name, provider=provider, runtime=runtime,
        size_gb=size_gb, family=family,
        tags=tags or [], context_length=ctx,
    )


# ─── Discovery Tests ───────────────────────────────────────

class TestFamilyDetection(unittest.TestCase):
    """Test model family detection."""

    def test_qwen_family(self):
        self.assertEqual(_detect_family("qwen3.6"), "qwen")
        self.assertEqual(_detect_family("qwen2.5-coder"), "qwen")

    def test_llama_family(self):
        self.assertEqual(_detect_family("llama3.1"), "llama")
        self.assertEqual(_detect_family("codellama"), "llama")

    def test_mistral_family(self):
        self.assertEqual(_detect_family("mistral-7b"), "mistral")
        self.assertEqual(_detect_family("mixtral-8x7b"), "mistral")

    def test_deepseek_family(self):
        self.assertEqual(_detect_family("deepseek-r1"), "deepseek")

    def test_unknown(self):
        self.assertEqual(_detect_family("some-random-model"), "unknown")


class TestParamCount(unittest.TestCase):
    """Test parameter count parsing."""

    def test_explicit_in_name(self):
        self.assertEqual(_parse_param_count("llama3-70b", 0), "70B")
        self.assertEqual(_parse_param_count("qwen2.5-7b", 0), "7B")

    def test_from_size(self):
        self.assertIn("70B", _parse_param_count("unknown", 35))
        self.assertIn("35B", _parse_param_count("unknown", 20))
        self.assertIn("7B", _parse_param_count("unknown", 5))


class TestContextEstimation(unittest.TestCase):
    """Test context length estimation."""

    def test_explicit_context(self):
        self.assertEqual(_estimate_context("model-128k"), 128000)
        self.assertEqual(_estimate_context("model-32k"), 32768)

    def test_family_defaults(self):
        self.assertEqual(_estimate_context("qwen-7b"), 32768)
        self.assertEqual(_estimate_context("llama3"), 32768)

    def test_unknown(self):
        self.assertEqual(_estimate_context("random-model"), 4096)


class TestTagExtraction(unittest.TestCase):
    """Test tag extraction from model names."""

    def test_coding_tags(self):
        tags = _extract_tags("qwen-coder")
        self.assertIn("coding", tags)

    def test_chat_tags(self):
        tags = _extract_tags("llama3-instruct")
        self.assertIn("chat", tags)

    def test_vision_tags(self):
        tags = _extract_tags("llava-vision")
        self.assertIn("vision", tags)

    def test_no_tags(self):
        tags = _extract_tags("generic-model")
        self.assertEqual(tags, [])


class TestCloudDiscovery(unittest.TestCase):
    """Test cloud provider detection."""

    @patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test123"})
    def test_openai_detected(self):
        models = scan_cloud_providers()
        openai_models = [m for m in models if m.provider == "openai"]
        self.assertTrue(len(openai_models) > 0)
        self.assertEqual(openai_models[0].runtime, "cloud")

    @patch.dict(os.environ, {}, clear=True)
    def test_no_keys_no_models(self):
        # Clear all API keys
        for key in ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GROQ_API_KEY",
                     "TOGETHER_API_KEY", "GOOGLE_API_KEY", "OPENROUTER_API_KEY"]:
            os.environ.pop(key, None)
        models = scan_cloud_providers()
        self.assertEqual(len(models), 0)


# ─── Capability Engine Tests ───────────────────────────────

class TestCapabilityEngine(unittest.TestCase):
    """Test the capability analysis engine."""

    def setUp(self):
        self.engine = CapabilityEngine()

    def test_known_model_profile(self):
        model = _make_model("deepseek-r1", family="deepseek")
        profile = self.engine.analyze(model)
        self.assertGreater(profile.reasoning, 0.8)
        self.assertEqual(profile.best_capability, "reasoning")

    def test_coding_model(self):
        model = _make_model("qwen-coder", family="qwen", tags=["coding"])
        profile = self.engine.analyze(model)
        self.assertGreaterEqual(profile.coding, 0.8)

    def test_unknown_model_heuristic(self):
        model = _make_model("totally-unknown", family="unknown", size_gb=15)
        profile = self.engine.analyze(model)
        self.assertGreater(profile.reasoning, 0.3)  # should have some score
        self.assertGreater(profile.overall_score, 0)

    def test_cloud_speed_boost(self):
        local = _make_model("mistral", runtime="local", family="mistral")
        cloud = _make_model("mistral", runtime="cloud", family="mistral")
        lp = self.engine.analyze(local)
        cp = self.engine.analyze(cloud)
        self.assertGreaterEqual(cp.speed, lp.speed)

    def test_context_efficiency(self):
        small_ctx = _make_model("small", ctx=4096)
        large_ctx = _make_model("large", ctx=128000)
        sp = self.engine.analyze(small_ctx)
        lp = self.engine.analyze(large_ctx)
        self.assertGreater(lp.context_efficiency, sp.context_efficiency)

    def test_best_for_capability(self):
        self.engine.analyze(_make_model("fast-model", family="gemma", size_gb=2))
        self.engine.analyze(_make_model("smart-model", family="deepseek", size_gb=20))
        best_speed = self.engine.best_for_capability("speed")
        self.assertIsNotNone(best_speed)

    def test_ranked_for_capability(self):
        for name in ["model-a", "model-b", "model-c"]:
            self.engine.analyze(_make_model(name, size_gb=5))
        ranked = self.engine.ranked_for_capability("reasoning")
        self.assertLessEqual(len(ranked), 5)

    def test_analyze_all(self):
        models = [_make_model(f"m{i}", size_gb=i + 1) for i in range(3)]
        profiles = self.engine.analyze_all(models)
        self.assertEqual(len(profiles), 3)

    def test_summary(self):
        self.engine.analyze(_make_model("test"))
        summary = self.engine.get_summary()
        self.assertEqual(summary["total_models"], 1)


# ─── Hardware Analyzer Tests ───────────────────────────────

class TestHardwareAnalyzer(unittest.TestCase):
    """Test hardware detection."""

    def test_profile_basic(self):
        analyzer = HardwareAnalyzer()
        profile = analyzer.analyze()
        self.assertGreater(profile.cpu_cores, 0)
        self.assertIn(profile.os_name, ["Windows", "Linux", "Darwin"])
        self.assertGreater(len(profile.python_version), 0)

    def test_can_run_locally(self):
        profile = HardwareProfile(max_local_model_gb=10.0)
        self.assertTrue(profile.can_run_locally(5.0))
        self.assertFalse(profile.can_run_locally(15.0))

    def test_allocation_advice(self):
        analyzer = HardwareAnalyzer()
        analyzer.analyze()
        advice = analyzer.get_allocation_advice(5.0)
        self.assertIn("can_run_locally", advice)
        self.assertIn("recommended_runtime", advice)


# ─── Fallback Router Tests ─────────────────────────────────

class TestFallbackRouter(unittest.TestCase):
    """Test smart fallback routing."""

    def setUp(self):
        self.router = FallbackRouter()
        self.router.set_default_chain(["ollama/qwen", "ollama/mistral", "openai/gpt-4o"])

    def test_default_chain(self):
        chain = self.router.get_chain()
        self.assertEqual(len(chain), 3)

    def test_named_chain(self):
        self.router.set_chain("coder", ["ollama/qwen-coder", "openai/gpt-4o"])
        chain = self.router.get_chain("coder")
        self.assertEqual(len(chain), 2)

    def test_health_tracking(self):
        self.router.record_success("ollama/qwen", latency_ms=100)
        h = self.router._health["ollama/qwen"]
        self.assertTrue(h.is_healthy)
        self.assertEqual(h.total_successes, 1)

    def test_circuit_breaker(self):
        key = "ollama/bad-model"
        for _ in range(5):
            self.router.record_failure(key, "timeout")
        self.assertFalse(self.router.is_healthy(key))
        h = self.router._health[key]
        self.assertTrue(h.circuit_open)

    def test_get_next_healthy(self):
        # All healthy by default
        self.assertEqual(self.router.get_next_healthy(), "ollama/qwen")

        # Mark first as unhealthy
        for _ in range(5):
            self.router.record_failure("ollama/qwen")
        self.assertEqual(self.router.get_next_healthy(), "ollama/mistral")

    def test_health_report(self):
        self.router.record_success("ollama/qwen", 50)
        self.router.record_failure("ollama/mistral", "error")
        report = self.router.get_health_report()
        self.assertEqual(len(report), 2)

    def test_provider_health_score(self):
        h = ProviderHealth(model_key="test")
        self.assertEqual(h.health_score, 1.0)
        h.circuit_open = True
        self.assertEqual(h.health_score, 0.0)


# ─── Orchestrator Tests ────────────────────────────────────

class TestModelOrchestrator(unittest.TestCase):
    """Test the model orchestrator (integration-level)."""

    def test_assignment_map(self):
        from app.model_orchestration.orchestrator import ModelAssignment
        a = ModelAssignment()
        a.set("researcher", "ollama/qwen", reason="Best reasoning")
        self.assertEqual(a["researcher"], "ollama/qwen")
        self.assertEqual(a.get_reason("researcher"), "Best reasoning")

    def test_agent_requirements_exist(self):
        from app.model_orchestration.orchestrator import AGENT_REQUIREMENTS
        self.assertIn("researcher", AGENT_REQUIREMENTS)
        self.assertIn("coder", AGENT_REQUIREMENTS)
        self.assertIn("critic", AGENT_REQUIREMENTS)
        self.assertIn("default", AGENT_REQUIREMENTS)

    @patch("app.model_orchestration.orchestrator.discover_all")
    @patch("app.model_orchestration.orchestrator.get_model_manager")
    def test_initialize(self, mock_mgr, mock_discover):
        from app.model_orchestration.orchestrator import ModelOrchestrator

        # Mock discovery
        mock_discover.return_value = DiscoveryResult(
            models=[
                _make_model("qwen3.6", family="qwen", size_gb=23, ctx=32768),
            ],
            local_count=1, cloud_count=0,
        )
        mock_mgr.return_value = MagicMock()
        mock_mgr.return_value.list_providers.return_value = [{"key": "ollama/qwen3.6"}]

        orch = ModelOrchestrator()
        summary = orch.initialize()

        self.assertEqual(summary["models_discovered"], 1)
        self.assertTrue(orch._initialized)
        self.assertIn("default", orch._assignments)

    @patch("app.model_orchestration.orchestrator.discover_all")
    @patch("app.model_orchestration.orchestrator.get_model_manager")
    def test_override(self, mock_mgr, mock_discover):
        from app.model_orchestration.orchestrator import ModelOrchestrator

        mock_discover.return_value = DiscoveryResult(
            models=[_make_model("qwen3.6", family="qwen")],
            local_count=1, cloud_count=0,
        )
        mock_mgr.return_value = MagicMock()
        mock_mgr.return_value.list_providers.return_value = []

        orch = ModelOrchestrator()
        orch.initialize()
        orch.override_model("coder", "openai/gpt-4o")
        self.assertEqual(orch.get_model_for("coder"), "openai/gpt-4o")

    @patch("app.model_orchestration.orchestrator.discover_all")
    @patch("app.model_orchestration.orchestrator.get_model_manager")
    def test_get_full_status(self, mock_mgr, mock_discover):
        from app.model_orchestration.orchestrator import ModelOrchestrator

        mock_discover.return_value = DiscoveryResult(
            models=[_make_model("test")], local_count=1, cloud_count=0,
        )
        mock_mgr.return_value = MagicMock()
        mock_mgr.return_value.list_providers.return_value = []

        orch = ModelOrchestrator()
        orch.initialize()
        status = orch.get_full_status()
        self.assertTrue(status["initialized"])
        self.assertIn("assignments", status)
        self.assertIn("hardware", status)


if __name__ == "__main__":
    unittest.main()
