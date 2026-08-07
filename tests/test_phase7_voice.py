"""
Tests for Phase 7 — Voice Agent & Desktop UI.

Tests cover:
  - VoiceCommander intent parsing (8 tests)
  - VoiceCommander command routing (4 tests)
  - WhisperTranscriber interface (2 tests)
  - VoiceSpeaker interface (2 tests)
  - VoiceAgent pipeline (3 tests)
"""

import os
import sys
import pytest
from unittest.mock import MagicMock, patch

# Ensure project root is on the path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# ═══════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def mock_context(tmp_path):
    """Build a minimal mock context for testing the commander."""
    from app.core.registry import ToolRegistry, Tool
    from app.core.session import SessionManager
    from app.memory.store import StructuredMemory
    from app.cognitive.failure_analysis import FailureAnalyzer
    from app.cognitive.strategy_optimizer import StrategyOptimizer
    from app.cognitive.knowledge_graph import KnowledgeGraph
    from app.cognitive.reflection_analytics import ReflectionAnalytics
    from app.cognitive.autonomous_reflection import AutonomousReflector
    from app.cognitive.memory_evolution import MemoryEvolution
    from app.cognitive.meta_agent import MetaLearningAgent
    from app.agent import Agent

    registry = ToolRegistry()
    registry.register(Tool(
        "answer", lambda q: f"Test answer: {q}",
        "Test answer tool", "reasoning",
    ))
    registry.register(Tool(
        "search", lambda q: f"Search result: {q}",
        "Test search", "search",
    ))

    memory = StructuredMemory()
    session = SessionManager()
    session.create_session()

    fa = FailureAnalyzer(log_file=str(tmp_path / "fa.json"))
    so = StrategyOptimizer(log_file=str(tmp_path / "so.json"))
    kg = KnowledgeGraph(graph_file=str(tmp_path / "kg.json"))
    ra = ReflectionAnalytics(log_file=str(tmp_path / "ra.json"))
    me = MemoryEvolution(state_file=str(tmp_path / "evo.json"))
    ar = AutonomousReflector(
        failure_analyzer=fa, strategy_optimizer=so,
        reflection_analytics=ra,
        reviews_file=str(tmp_path / "reviews.json"),
    )
    meta = MetaLearningAgent(
        memory_evolution=me, failure_analyzer=fa,
        strategy_optimizer=so, knowledge_graph=kg,
        reflection_analytics=ra, autonomous_reflector=ar,
    )

    agent = Agent(
        registry=registry, memory=memory, session=session,
        failure_analyzer=fa, strategy_optimizer=so,
        reflection_analytics=ra, knowledge_graph=kg,
        memory_evolution=me, meta_agent=meta,
    )

    # Mock metrics
    metrics = MagicMock()
    metrics.get_summary.return_value = {
        "total_queries": 10,
        "total_tool_executions": 8,
        "tool_failures": 1,
        "total_tokens": 5000,
    }

    # Mock persona manager
    persona_mgr = MagicMock()
    persona_mgr.active_name = "default"
    persona_mgr.list_personas.return_value = [
        {"name": "default", "active": True, "depth": 3, "tools": [], "description": "Default persona"},
    ]

    return {
        "agent": agent,
        "registry": registry,
        "memory": memory,
        "session": session,
        "metrics": metrics,
        "persona_mgr": persona_mgr,
        "failure_analyzer": fa,
        "strategy_optimizer": so,
        "knowledge_graph": kg,
        "reflection_analytics": ra,
        "mem_evolution": me,
        "meta_agent": meta,
    }


# ═══════════════════════════════════════════════════════════════════
# VoiceCommander Intent Parsing Tests
# ═══════════════════════════════════════════════════════════════════

class TestVoiceCommanderIntentParsing:
    """Tests for parsing voice commands into intents."""

    def _make_commander(self, ctx):
        from app.voice.commander import VoiceCommander
        return VoiceCommander(ctx)

    def test_parse_exit(self, mock_context):
        """Should recognize exit/quit commands."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("exit")
        assert intent.intent == "exit"
        assert intent.action == "system.exit"

    def test_parse_delegate(self, mock_context):
        """Should parse delegate commands with query extraction."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("delegate What is machine learning?")
        assert intent.intent == "delegate"
        assert intent.action == "coordinator.single"
        assert "machine learning" in intent.query.lower()

    def test_parse_team(self, mock_context):
        """Should parse team/multi-agent commands."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("team compare Python vs Java")
        assert intent.intent == "team"
        assert intent.action == "coordinator.parallel"

    def test_parse_goal(self, mock_context):
        """Should parse goal/workflow commands."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("goal Research AI trends and write a report")
        assert intent.intent == "goal"
        assert intent.action == "executive.workflow"
        assert "research" in intent.query.lower()

    def test_parse_cognitive(self, mock_context):
        """Should recognize cognitive health queries."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("cognitive health")
        assert intent.intent == "cognitive"
        assert intent.action == "cognitive.health"

    def test_parse_optimize(self, mock_context):
        """Should recognize optimize commands."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("run optimization")
        assert intent.intent == "optimize"
        assert intent.action == "cognitive.optimize"

    def test_parse_recall(self, mock_context):
        """Should parse recall/memory search commands."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("recall machine learning")
        assert intent.intent == "recall"
        assert intent.action == "memory.recall"
        assert "machine learning" in intent.query.lower()

    def test_parse_fallback_to_query(self, mock_context):
        """Unrecognized text should fall back to agent.run."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("What is the capital of France?")
        assert intent.intent == "query"
        assert intent.action == "agent.run"
        assert "capital" in intent.query.lower()

    def test_parse_switch_persona(self, mock_context):
        """Should parse persona switching."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("persona research")
        assert intent.intent == "switch_persona"
        assert intent.action == "config.persona"
        assert "research" in intent.query.lower()

    def test_parse_browse(self, mock_context):
        """Should parse browse commands with URL."""
        cmd = self._make_commander(mock_context)
        intent = cmd.parse_intent("browse https://python.org")
        assert intent.intent == "browse"
        assert intent.action == "executive.browse"
        assert "python.org" in intent.query


# ═══════════════════════════════════════════════════════════════════
# VoiceCommander Execution Tests
# ═══════════════════════════════════════════════════════════════════

class TestVoiceCommanderExecution:
    """Tests for executing parsed intents."""

    def _make_commander(self, ctx):
        from app.voice.commander import VoiceCommander
        return VoiceCommander(ctx)

    def test_execute_help(self, mock_context):
        """Help command should return usage text."""
        cmd = self._make_commander(mock_context)
        result = cmd.process("help")
        assert result["success"]
        assert "speak_text" in result
        assert len(result["speak_text"]) > 50  # Should be substantial

    def test_execute_cognitive_health(self, mock_context):
        """Cognitive command should return health data."""
        cmd = self._make_commander(mock_context)
        result = cmd.process("cognitive")
        assert result["success"]
        assert "healthy" in result["speak_text"].lower() or "cognitive" in result["speak_text"].lower()

    def test_execute_optimize(self, mock_context):
        """Optimize command should run a cycle."""
        cmd = self._make_commander(mock_context)
        result = cmd.process("optimize")
        assert result["success"]
        assert "cycle" in result["speak_text"].lower()

    def test_execute_metrics(self, mock_context):
        """Metrics command should return stats."""
        cmd = self._make_commander(mock_context)
        result = cmd.process("metrics")
        assert result["success"]
        assert "10" in result["speak_text"]  # total_queries = 10

    def test_execute_tools(self, mock_context):
        """Tools command should list tools."""
        cmd = self._make_commander(mock_context)
        result = cmd.process("tools")
        assert result["success"]
        assert "answer" in result["speak_text"].lower()

    def test_command_history_tracking(self, mock_context):
        """Commander should track command history."""
        cmd = self._make_commander(mock_context)
        cmd.process("help")
        cmd.process("cognitive")
        history = cmd.get_history()
        assert len(history) == 2
        assert history[0]["intent"] == "help"
        assert history[1]["intent"] == "cognitive"

    def test_commander_stats(self, mock_context):
        """Should provide aggregate stats."""
        cmd = self._make_commander(mock_context)
        cmd.process("help")
        cmd.process("help")
        cmd.process("cognitive")
        stats = cmd.get_stats()
        assert stats["total_commands"] == 3
        assert stats["success_rate"] > 0


# ═══════════════════════════════════════════════════════════════════
# WhisperTranscriber Tests
# ═══════════════════════════════════════════════════════════════════

class TestWhisperTranscriber:
    """Tests for the Whisper transcriber interface."""

    def test_transcriber_init(self):
        """Transcriber should initialize without loading model."""
        from app.voice.transcriber import WhisperTranscriber
        t = WhisperTranscriber(model_name="base", language="en")
        assert t.model_name == "base"
        assert t.language == "en"
        assert not t.is_loaded  # Model not loaded yet

    def test_transcriber_status(self):
        """Status should reflect initialization state."""
        from app.voice.transcriber import WhisperTranscriber
        t = WhisperTranscriber(model_name="small", language="fr")
        status = t.get_status()
        assert status["model"] == "small"
        assert status["language"] == "fr"
        assert status["loaded"] is False


# ═══════════════════════════════════════════════════════════════════
# VoiceSpeaker Tests
# ═══════════════════════════════════════════════════════════════════

class TestVoiceSpeaker:
    """Tests for the TTS speaker interface."""

    def test_speaker_init(self):
        """Speaker should initialize with default settings."""
        from app.voice.speaker import VoiceSpeaker
        s = VoiceSpeaker(rate=200, volume=0.8)
        assert s.rate == 200
        assert s.volume == 0.8
        assert not s.is_speaking

    def test_sentence_splitting(self):
        """Should split text into sentences for natural delivery."""
        from app.voice.speaker import VoiceSpeaker
        sentences = VoiceSpeaker._split_sentences(
            "Hello there. How are you? I'm fine! Let me help."
        )
        assert len(sentences) == 4
        assert sentences[0] == "Hello there."


# ═══════════════════════════════════════════════════════════════════
# VoiceAgent Pipeline Tests
# ═══════════════════════════════════════════════════════════════════

class TestVoiceAgentPipeline:
    """Tests for the VoiceAgent pipeline coordinator."""

    def _make_agent(self, ctx):
        from app.voice.agent import VoiceAgent
        return VoiceAgent(context=ctx, whisper_model="base")

    def test_agent_init(self, mock_context):
        """VoiceAgent should initialize all subsystems."""
        va = self._make_agent(mock_context)
        assert not va.is_active
        assert not va.is_processing

    def test_process_text_help(self, mock_context):
        """Text input should route through commander."""
        va = self._make_agent(mock_context)
        va.speaker = MagicMock()  # Mock speaker to avoid TTS
        va.speaker.speak = MagicMock()

        result = va.process_text("help")
        assert result["success"]
        assert result["intent"] == "help"

    def test_conversation_history(self, mock_context):
        """Should track conversation history."""
        va = self._make_agent(mock_context)
        va.speaker = MagicMock()
        va.speaker.speak = MagicMock()

        va.process_text("help")
        va.process_text("cognitive")
        history = va.get_conversation_history()
        assert len(history) == 2
        assert history[0]["intent"] == "help"
        assert history[1]["intent"] == "cognitive"

    def test_status_report(self, mock_context):
        """Should return a full status report."""
        va = self._make_agent(mock_context)
        status = va.get_status()
        assert "active" in status
        assert "listener" in status
        assert "transcriber" in status
        assert "speaker" in status
        assert "commander" in status

    def test_stats(self, mock_context):
        """Should return summary stats."""
        va = self._make_agent(mock_context)
        va.speaker = MagicMock()
        va.speaker.speak = MagicMock()

        va.process_text("help")
        stats = va.get_stats()
        assert stats["total_conversations"] == 1
        assert stats["whisper_model"] == "base"
