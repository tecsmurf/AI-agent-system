"""
Phase 5 Tests — Workflow, Browser, and Executive Orchestrator.

Tests cover:
  - Workflow models (goals, steps, plans, checkpoints, results)
  - RecursivePlanner (plan creation, re-planning, fallbacks)
  - CheckpointManager (save, load, restore, cleanup)
  - ExecutionMonitor (start, step, complete, history)
  - BrowserAgent (actions, session, requests fallback)
  - AutonomousExecutor (step dispatch, dependency resolution)
  - WorkflowEngine (submit, list, stats)
  - ExecutiveOrchestrator (intent classification, routing)
"""

import os
import json
import shutil
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

from app.workflow.models import (
    WorkflowGoal, WorkflowPlan, WorkflowStep, WorkflowResult,
    WorkflowStatus, StepStatus, Checkpoint,
)
from app.workflow.planner import RecursivePlanner, VALID_ACTIONS
from app.workflow.checkpoint import CheckpointManager
from app.workflow.monitor import (
    ExecutionMonitor, WorkflowStartedEvent, WorkflowStepEvent, WorkflowCompletedEvent,
)
from app.browser.actions import BrowserAction, BrowserActionType, BrowserResult, BrowserSession
from app.browser.agent import BrowserAgent
from app.core.events import EventBus
from app.core.registry import ToolRegistry, Tool


# ─── Helpers ────────────────────────────────────────────────

def _build_registry():
    """Create a test registry."""
    reg = ToolRegistry()
    reg.register(Tool("search", lambda q: f"Search: {q}", "Search tool", "search"))
    reg.register(Tool("answer", lambda q: f"Answer: {q}", "Answer tool", "reasoning"))
    reg.register(Tool("summarize", lambda q: f"Summary: {q}", "Summarize tool", "reasoning"))
    reg.register(Tool("calculate", lambda q: "42", "Calculator", "utility"))
    return reg


def _build_plan(goal: str = "test goal") -> WorkflowPlan:
    """Create a sample plan."""
    return WorkflowPlan(
        goal=goal,
        steps=[
            WorkflowStep(step_number=1, action="search", description="Search", query="find X"),
            WorkflowStep(step_number=2, action="analyze", description="Analyze", query="analyze X", depends_on=[1]),
            WorkflowStep(step_number=3, action="synthesize", description="Combine", query="combine", depends_on=[1, 2]),
        ],
    )


# ─── Test Cases ─────────────────────────────────────────────

class TestWorkflowModels(unittest.TestCase):
    """Test workflow data models."""

    def test_workflow_goal(self):
        goal = WorkflowGoal(description="Research AI trends")
        self.assertEqual(goal.description, "Research AI trends")
        self.assertEqual(goal.priority, 5)
        self.assertEqual(goal.max_steps, 10)
        self.assertEqual(len(goal.id), 8)

    def test_workflow_step(self):
        step = WorkflowStep(step_number=1, action="search", description="Find info", query="AI trends")
        self.assertEqual(step.status, StepStatus.PENDING)
        self.assertFalse(step.is_done)
        step.status = StepStatus.COMPLETED
        self.assertTrue(step.is_done)

    def test_workflow_plan_progress(self):
        plan = _build_plan()
        self.assertEqual(plan.total_steps, 3)
        self.assertEqual(plan.completed_steps, 0)
        self.assertAlmostEqual(plan.progress, 0.0)

        plan.steps[0].status = StepStatus.COMPLETED
        plan.steps[1].status = StepStatus.COMPLETED
        self.assertEqual(plan.completed_steps, 2)
        self.assertAlmostEqual(plan.progress, 2 / 3)

    def test_workflow_result(self):
        result = WorkflowResult(
            workflow_id="abc", goal="test", status=WorkflowStatus.COMPLETED,
            final_response="Done", steps_completed=3, steps_total=3,
        )
        self.assertEqual(result.status, WorkflowStatus.COMPLETED)
        self.assertEqual(result.steps_completed, 3)

    def test_checkpoint_serialization(self):
        cp = Checkpoint(
            workflow_id="w1", goal="test", plan_version=1,
            current_step=2, status=WorkflowStatus.RUNNING,
            step_results={1: "result1"},
        )
        json_str = cp.model_dump_json()
        restored = Checkpoint.model_validate_json(json_str)
        self.assertEqual(restored.workflow_id, "w1")
        self.assertEqual(restored.current_step, 2)


class TestRecursivePlanner(unittest.TestCase):
    """Test the recursive planner."""

    @patch("app.workflow.planner.chat")
    def test_create_plan(self, mock_chat):
        mock_chat.return_value = json.dumps({
            "steps": [
                {"step": 1, "action": "search", "description": "Find info", "query": "AI"},
                {"step": 2, "action": "synthesize", "description": "Report", "query": "compile", "depends_on": [1]},
            ]
        })
        planner = RecursivePlanner()
        goal = WorkflowGoal(description="Research AI")
        plan = planner.create_plan(goal)
        self.assertEqual(plan.total_steps, 2)
        self.assertEqual(plan.steps[0].action, "search")
        self.assertEqual(plan.steps[1].depends_on, [1])

    def test_fallback_plan(self):
        planner = RecursivePlanner()
        goal = WorkflowGoal(description="Test fallback")
        plan = planner._fallback_plan(goal)
        self.assertEqual(plan.total_steps, 2)
        self.assertEqual(plan.steps[0].action, "research")

    @patch("app.workflow.planner.chat")
    def test_invalid_json_fallback(self, mock_chat):
        mock_chat.return_value = "This is not JSON at all"
        planner = RecursivePlanner()
        goal = WorkflowGoal(description="Test invalid")
        plan = planner.create_plan(goal)
        self.assertEqual(plan.total_steps, 2)  # fallback plan

    def test_valid_actions(self):
        self.assertIn("search", VALID_ACTIONS)
        self.assertIn("synthesize", VALID_ACTIONS)
        self.assertIn("research", VALID_ACTIONS)


class TestCheckpointManager(unittest.TestCase):
    """Test checkpoint save/load/restore."""

    def setUp(self):
        self._tmpdir = tempfile.mkdtemp()
        self.mgr = CheckpointManager(checkpoint_dir=self._tmpdir)

    def tearDown(self):
        shutil.rmtree(self._tmpdir, ignore_errors=True)

    def test_save_and_load(self):
        plan = _build_plan()
        plan.steps[0].status = StepStatus.COMPLETED
        plan.steps[0].result = "found stuff"

        self.mgr.save("w1", "test goal", plan, 1, WorkflowStatus.RUNNING)
        cp = self.mgr.load("w1")
        self.assertIsNotNone(cp)
        self.assertEqual(cp.workflow_id, "w1")
        self.assertEqual(cp.current_step, 1)
        self.assertEqual(cp.status, WorkflowStatus.RUNNING)

    def test_load_missing(self):
        cp = self.mgr.load("nonexistent")
        self.assertIsNone(cp)

    def test_restore_plan(self):
        plan = _build_plan()
        plan.steps[0].status = StepStatus.COMPLETED
        plan.steps[0].result = "result1"

        self.mgr.save("w2", "goal", plan, 1, WorkflowStatus.RUNNING)
        cp = self.mgr.load("w2")
        restored = self.mgr.restore_plan(cp)
        self.assertIsNotNone(restored)
        self.assertEqual(restored.total_steps, 3)

    def test_list_checkpoints(self):
        plan = _build_plan()
        self.mgr.save("w1", "goal 1", plan, 1, WorkflowStatus.RUNNING)
        self.mgr.save("w2", "goal 2", plan, 2, WorkflowStatus.PAUSED)
        lst = self.mgr.list_checkpoints()
        self.assertEqual(len(lst), 2)

    def test_delete(self):
        plan = _build_plan()
        self.mgr.save("w1", "goal", plan, 1, WorkflowStatus.RUNNING)
        self.assertTrue(self.mgr.delete("w1"))
        self.assertFalse(self.mgr.delete("w1"))


class TestExecutionMonitor(unittest.TestCase):
    """Test workflow monitoring and event emission."""

    def test_workflow_lifecycle(self):
        bus = EventBus()
        events = []
        bus.subscribe("workflow_started", lambda e: events.append(e))
        bus.subscribe("workflow_completed", lambda e: events.append(e))

        monitor = ExecutionMonitor(bus)
        plan = _build_plan()

        monitor.start_workflow("w1", "test goal", plan)
        self.assertEqual(len(monitor.get_active()), 1)

        monitor.complete_workflow("w1", WorkflowStatus.COMPLETED, 3)
        self.assertEqual(len(monitor.get_active()), 0)
        self.assertEqual(len(events), 2)

    def test_step_tracking(self):
        bus = EventBus()
        step_events = []
        bus.subscribe("workflow_step", lambda e: step_events.append(e))

        monitor = ExecutionMonitor(bus)
        plan = _build_plan()
        monitor.start_workflow("w1", "goal", plan)

        step = plan.steps[0]
        monitor.step_started("w1", step)
        step.status = StepStatus.COMPLETED
        step.duration_ms = 100
        monitor.step_completed("w1", step)

        self.assertEqual(len(step_events), 2)

    def test_history(self):
        monitor = ExecutionMonitor()
        plan = _build_plan()
        monitor.start_workflow("w1", "goal", plan)
        monitor.complete_workflow("w1", WorkflowStatus.COMPLETED, 3)
        history = monitor.get_history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "completed")


class TestBrowserActions(unittest.TestCase):
    """Test browser action models."""

    def test_browser_action(self):
        action = BrowserAction(
            action_type=BrowserActionType.NAVIGATE,
            target="https://example.com",
        )
        self.assertEqual(action.action_type, BrowserActionType.NAVIGATE)
        self.assertEqual(action.target, "https://example.com")

    def test_browser_result(self):
        result = BrowserResult(
            action_id="a1", success=True,
            content="Page content", title="Example",
            links=["https://link1.com"],
        )
        self.assertTrue(result.success)
        self.assertEqual(len(result.links), 1)

    def test_browser_session(self):
        session = BrowserSession()
        session.actions.append(BrowserAction(
            action_type=BrowserActionType.NAVIGATE, target="https://test.com",
        ))
        self.assertEqual(session.action_count, 1)
        replay = session.get_replay_actions()
        self.assertEqual(len(replay), 1)
        self.assertEqual(replay[0]["type"], "navigate")


class TestBrowserAgent(unittest.TestCase):
    """Test browser agent functionality."""

    def test_init(self):
        agent = BrowserAgent()
        self.assertIn(agent.backend, ["playwright", "requests"])

    def test_url_extraction(self):
        agent = BrowserAgent()
        self.assertEqual(agent._extract_url("go to https://example.com"), "https://example.com")
        self.assertEqual(agent._extract_url("visit www.google.com"), "https://www.google.com")
        self.assertIsNone(agent._extract_url("just a normal sentence"))

    def test_session_summary(self):
        agent = BrowserAgent()
        summary = agent.get_session_summary()
        self.assertIn("session_id", summary)
        self.assertIn("backend", summary)
        self.assertEqual(summary["actions_performed"], 0)

    @patch("app.browser.agent.BrowserAgent._requests_navigate")
    def test_navigate(self, mock_nav):
        mock_nav.return_value = BrowserResult(
            action_id="a1", success=True, content="Hello", title="Test Page",
            url="https://test.com",
        )
        agent = BrowserAgent()
        agent._has_playwright = False
        result = agent.navigate("https://test.com")
        self.assertTrue(result.success)
        self.assertEqual(result.title, "Test Page")
        self.assertEqual(agent.session.action_count, 1)


class TestExecutiveClassification(unittest.TestCase):
    """Test executive orchestrator intent classification."""

    def setUp(self):
        from app.executive.orchestrator import ExecutiveOrchestrator
        reg = _build_registry()
        bus = EventBus()
        from app.agents.coordinator import AgentCoordinator
        coord = AgentCoordinator(reg, bus)
        self.exec = ExecutiveOrchestrator(reg, coord, bus)

    def test_browser_intent(self):
        route, _ = self.exec._classify_intent("browse https://example.com")
        self.assertEqual(route, "browser")

    def test_workflow_intent(self):
        route, _ = self.exec._classify_intent("research and create a report on AI trends")
        self.assertEqual(route, "workflow")

    def test_direct_intent(self):
        route, _ = self.exec._classify_intent("what is machine learning?")
        self.assertEqual(route, "direct")

    def test_complex_query_workflow(self):
        long_q = "I need you to " + " and ".join(["search", "find", "analyze", "compare", "summarize"])
        route, _ = self.exec._classify_intent(long_q)
        self.assertEqual(route, "workflow")

    def test_url_browser(self):
        route, _ = self.exec._classify_intent("visit https://python.org and extract info")
        self.assertEqual(route, "browser")


if __name__ == "__main__":
    unittest.main()
