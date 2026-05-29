"""Tests for Phase 4 — Multi-Agent System."""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.agents.protocols import AgentMessage, AgentTask, AgentCapability
from app.agents.base import BaseSpecialist
from app.agents.researcher import ResearcherAgent
from app.agents.coder import CoderAgent
from app.agents.critic import CriticAgent
from app.agents.analyst import AnalystAgent
from app.agents.coordinator import AgentCoordinator, CoordinatorResult
from app.core.registry import ToolRegistry, Tool
from app.core.events import EventBus


def _build_registry():
    """Create a minimal test registry."""
    reg = ToolRegistry()
    reg.register(Tool("search", lambda q: f"Search result for: {q}", "Search tool", "search"))
    reg.register(Tool("answer", lambda q: f"Answer for: {q}", "Answer tool", "reasoning"))
    reg.register(Tool("calculate", lambda q: "42", "Calculator", "utility"))
    return reg


class TestProtocols:
    def test_agent_message(self):
        msg = AgentMessage(sender="researcher", receiver="coordinator", content="Done")
        assert msg.id
        assert msg.sender == "researcher"
        assert msg.msg_type == "request"

    def test_agent_task(self):
        task = AgentTask(query="What is AI?", task_type="research")
        assert task.status == "pending"
        assert task.id

    def test_agent_capability(self):
        cap = AgentCapability(name="Test", role="testing", description="Test agent")
        assert cap.name == "Test"
        assert cap.confidence_threshold == 0.7


class TestSpecialists:
    def test_researcher_capability(self):
        reg = _build_registry()
        agent = ResearcherAgent(reg)
        assert agent.capability.name == "Researcher"
        assert "search" in agent.capability.preferred_tools

    def test_researcher_can_handle(self):
        reg = _build_registry()
        agent = ResearcherAgent(reg)
        assert agent.can_handle("What is machine learning?") > 0
        assert agent.can_handle("xyz123") == 0

    def test_researcher_execute(self):
        reg = _build_registry()
        agent = ResearcherAgent(reg)
        task = AgentTask(query="test search query", task_type="research")
        result = agent.execute(task)
        assert result.status == "completed"
        assert result.confidence > 0
        assert result.result  # Non-empty
        assert result.duration_ms > 0

    def test_coder_capability(self):
        reg = _build_registry()
        agent = CoderAgent(reg)
        assert agent.capability.name == "Coder"
        assert agent.can_handle("write a Python function") > 0

    def test_critic_capability(self):
        reg = _build_registry()
        agent = CriticAgent(reg)
        assert agent.capability.name == "Critic"
        assert agent.can_handle("review this code") > 0

    def test_analyst_capability(self):
        reg = _build_registry()
        agent = AnalystAgent(reg)
        assert agent.capability.name == "Analyst"
        assert agent.can_handle("compare Python vs Java") > 0

    def test_analyst_execute(self):
        reg = _build_registry()
        agent = AnalystAgent(reg)
        task = AgentTask(query="calculate average score", task_type="analysis")
        result = agent.execute(task)
        assert result.status in ("completed", "failed")


class TestCoordinator:
    def test_init(self):
        reg = _build_registry()
        coord = AgentCoordinator(registry=reg)
        agents = coord.list_agents()
        assert len(agents) == 4  # researcher, coder, critic, analyst

    def test_select_agent_research(self):
        reg = _build_registry()
        coord = AgentCoordinator(registry=reg)
        name, agent = coord._select_agent("What is machine learning?")
        assert name == "researcher"

    def test_select_agent_code(self):
        reg = _build_registry()
        coord = AgentCoordinator(registry=reg)
        name, agent = coord._select_agent("write a Python function")
        assert name == "coder"

    def test_select_agent_analysis(self):
        reg = _build_registry()
        coord = AgentCoordinator(registry=reg)
        name, agent = coord._select_agent("compare Python vs Java")
        assert name == "analyst"

    def test_run_single(self):
        reg = _build_registry()
        coord = AgentCoordinator(registry=reg)
        result = coord.run_single("search for information about AI")
        assert isinstance(result, CoordinatorResult)
        assert result.response
        assert result.primary_agent
        assert len(result.tasks) == 1

    def test_run_auto_mode(self):
        reg = _build_registry()
        coord = AgentCoordinator(registry=reg)
        result = coord.run("tell me about Python", mode="auto")
        assert isinstance(result, CoordinatorResult)
        assert result.response

    def test_stats(self):
        reg = _build_registry()
        coord = AgentCoordinator(registry=reg)
        coord.run_single("test query")
        stats = coord.get_stats()
        assert stats["total_tasks"] >= 1
        assert stats["agents"] == 4

    def test_event_emission(self):
        reg = _build_registry()
        bus = EventBus()
        events_received = []
        bus.subscribe("agent_delegated", lambda e: events_received.append(e))
        bus.subscribe("agent_completed", lambda e: events_received.append(e))

        coord = AgentCoordinator(registry=reg, event_bus=bus)
        coord.run_single("search query")

        assert len(events_received) >= 2  # delegated + completed
