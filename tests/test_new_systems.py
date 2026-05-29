"""Tests for new systems: events, state machine, retry, personas, metrics, prompts."""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.events import EventBus, ToolExecutedEvent, StateChangedEvent
from app.core.state_machine import AgentStateMachine, AgentState
from app.core.retry import RetryPolicy, with_retry
from app.core.personas import PersonaManager
from app.core.metrics import MetricsCollector
from app.core.prompts import PromptManager
from app.core.graph import ExecutionGraph
from app.memory.advanced import ShortTermMemory, EpisodicMemory, SemanticMemory
from app.models import MemoryEntry


class TestEventBus:
    def test_subscribe_and_emit(self):
        bus = EventBus()
        received = []
        bus.subscribe("tool_executed", lambda e: received.append(e))
        bus.emit(ToolExecutedEvent(tool_name="search"))
        assert len(received) == 1
        assert received[0].tool_name == "search"

    def test_history(self):
        bus = EventBus()
        bus.emit(ToolExecutedEvent(tool_name="a"))
        bus.emit(ToolExecutedEvent(tool_name="b"))
        assert len(bus.get_history()) == 2
        assert len(bus.get_history("tool_executed")) == 2


class TestStateMachine:
    def test_valid_transition(self):
        sm = AgentStateMachine()
        assert sm.state == AgentState.IDLE
        sm.transition(AgentState.PREPROCESSING)
        assert sm.state == AgentState.PREPROCESSING

    def test_invalid_transition(self):
        sm = AgentStateMachine()
        import pytest
        with pytest.raises(ValueError):
            sm.transition(AgentState.REFLECTING)

    def test_execution_flow(self):
        sm = AgentStateMachine()
        sm.transition(AgentState.PREPROCESSING)
        sm.transition(AgentState.DECIDING)
        sm.transition(AgentState.EXECUTING)
        sm.transition(AgentState.VALIDATING)
        sm.transition(AgentState.REFLECTING)
        sm.transition(AgentState.COMPLETED)
        flow = sm.get_execution_flow()
        assert flow[-1] == "COMPLETED"
        assert len(flow) == 7


class TestRetryPolicy:
    def test_success_no_retry(self):
        result = with_retry(lambda: "ok", RetryPolicy(max_retries=2))
        assert result.success
        assert result.attempts == 1
        assert result.result == "ok"

    def test_failure_retries(self):
        call_count = [0]
        def fail():
            call_count[0] += 1
            raise ValueError("fail")
        result = with_retry(fail, RetryPolicy(max_retries=1, base_delay_seconds=0.01))
        assert not result.success
        assert result.attempts == 2
        assert "fail" in result.last_error

    def test_eventual_success(self):
        call_count = [0]
        def sometimes_fail():
            call_count[0] += 1
            if call_count[0] < 2:
                raise ValueError("not yet")
            return "done"
        result = with_retry(sometimes_fail, RetryPolicy(max_retries=2, base_delay_seconds=0.01))
        assert result.success
        assert result.attempts == 2


class TestPersonaManager:
    def test_default_persona(self):
        mgr = PersonaManager()
        assert mgr.active_name == "default"

    def test_switch_persona(self):
        mgr = PersonaManager()
        mgr.set_persona("research")
        assert mgr.active_name == "research"
        assert "research" in mgr.active.system_prompt.lower()

    def test_list_personas(self):
        mgr = PersonaManager()
        personas = mgr.list_personas()
        names = [p["name"] for p in personas]
        assert "default" in names
        assert "research" in names
        assert "coder" in names

    def test_invalid_persona(self):
        import pytest
        mgr = PersonaManager()
        with pytest.raises(ValueError):
            mgr.set_persona("nonexistent")


class TestMetricsCollector:
    def test_record_and_summary(self):
        m = MetricsCollector()
        m.record_query()
        m.record_query()
        m.record_tokens(100, "mistral", "ollama")
        m.record_tool_execution("search", 150.0, True)
        s = m.get_summary()
        assert s["total_queries"] == 2
        assert s["total_tokens"] == 100
        assert s["total_tool_executions"] == 1

    def test_latency_tracking(self):
        m = MetricsCollector()
        m.record_latency("llm", 100.0)
        m.record_latency("llm", 200.0)
        assert m._avg_latency()["llm"] == 150.0


class TestPromptManager:
    def test_load_prompt(self, tmp_path):
        pm = PromptManager(str(tmp_path))
        pm.save("test", 1, "Hello {user}!")
        result = pm.render("test", 1, user="World")
        assert result == "Hello World!"

    def test_list_prompts(self, tmp_path):
        pm = PromptManager(str(tmp_path))
        pm.save("a", 1, "test")
        pm.save("b", 2, "test2")
        prompts = pm.list_prompts()
        assert len(prompts) == 2


class TestAdvancedMemory:
    def test_short_term(self):
        stm = ShortTermMemory(max_size=5)
        for i in range(10):
            stm.add(MemoryEntry(query=f"q{i}", response=f"r{i}"))
        assert len(stm) == 5  # capped

    def test_episodic(self):
        em = EpisodicMemory()
        em.record_episode("q1", "r1", "search", [], 0.9, True)
        em.record_episode("q2", "r2", "answer", [], 0.3, False)
        assert em.get_success_rate() == 0.5

    def test_semantic(self):
        sm = SemanticMemory()
        sm.learn("python", "A programming language")
        sm.learn("python", "Created by Guido")
        assert len(sm.recall("python")) == 2
        assert len(sm.recall("java")) == 0
