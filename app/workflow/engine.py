"""
WorkflowEngine — Manages multiple workflows and provides a high-level API.

Entry point for the workflow system. Maintains a registry of active
and completed workflows, delegates to AutonomousExecutor, and provides
workflow listing, status, and resume capabilities.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.workflow.models import WorkflowGoal, WorkflowResult, WorkflowStatus
from app.workflow.executor import AutonomousExecutor
from app.workflow.checkpoint import CheckpointManager
from app.workflow.monitor import ExecutionMonitor
from app.agents.coordinator import AgentCoordinator
from app.core.registry import ToolRegistry
from app.core.events import EventBus

logger = logging.getLogger("agent.workflow.engine")


class WorkflowEngine:
    """
    High-level workflow management system.

    Features:
      - Submit goals for autonomous execution
      - Track active and completed workflows
      - Resume interrupted workflows from checkpoints
      - Workflow history and statistics
    """

    def __init__(
        self,
        registry: ToolRegistry,
        coordinator: AgentCoordinator,
        event_bus: EventBus = None,
    ):
        self.registry = registry
        self.coordinator = coordinator
        self.event_bus = event_bus or EventBus()
        self.executor = AutonomousExecutor(registry, coordinator, self.event_bus)
        self.checkpoint_mgr = CheckpointManager()
        self.monitor = ExecutionMonitor(self.event_bus)
        self._results: list[WorkflowResult] = []

        logger.info("WorkflowEngine initialized")

    def submit_goal(
        self,
        description: str,
        context: str = "",
        priority: int = 5,
        max_steps: int = 8,
        timeout_seconds: int = 300,
    ) -> WorkflowResult:
        """
        Submit a goal for autonomous execution.

        This is the main API for users to kick off autonomous workflows.
        """
        goal = WorkflowGoal(
            description=description,
            context=context,
            priority=priority,
            max_steps=max_steps,
            timeout_seconds=timeout_seconds,
        )

        logger.info(f"Goal submitted: '{description[:60]}' (id={goal.id})")

        result = self.executor.execute(goal)
        self._results.append(result)

        return result

    def resume_workflow(self, workflow_id: str) -> Optional[WorkflowResult]:
        """Resume a workflow from a saved checkpoint."""
        checkpoint = self.checkpoint_mgr.load(workflow_id)
        if not checkpoint:
            logger.error(f"No checkpoint for: {workflow_id}")
            return None

        goal = WorkflowGoal(
            description=checkpoint.goal,
            max_steps=10,
        )
        goal.id = workflow_id

        result = self.executor.resume(workflow_id, goal)
        if result:
            self._results.append(result)
        return result

    def list_workflows(self) -> list[dict]:
        """List all completed workflows."""
        return [
            {
                "id": r.workflow_id,
                "goal": r.goal[:60],
                "status": r.status.value,
                "steps": f"{r.steps_completed}/{r.steps_total}",
                "duration_ms": round(r.total_duration_ms, 0),
                "confidence": f"{r.confidence:.0%}",
            }
            for r in self._results
        ]

    def list_checkpoints(self) -> list[dict]:
        """List available checkpoints for resumable workflows."""
        return self.checkpoint_mgr.list_checkpoints()

    def get_active_workflows(self) -> list[dict]:
        """Get currently executing workflows."""
        return self.monitor.get_active()

    def get_history(self, limit: int = 10) -> list[dict]:
        """Get workflow execution history from the monitor."""
        return self.monitor.get_history(limit)

    def get_result(self, workflow_id: str) -> Optional[WorkflowResult]:
        """Get a specific workflow result by ID."""
        for r in self._results:
            if r.workflow_id == workflow_id:
                return r
        return None

    def get_stats(self) -> dict:
        """Get workflow engine statistics."""
        if not self._results:
            return {
                "total_workflows": 0,
                "completed": 0,
                "failed": 0,
                "checkpoints": len(self.checkpoint_mgr.list_checkpoints()),
            }

        completed = [r for r in self._results if r.status == WorkflowStatus.COMPLETED]
        failed = [r for r in self._results if r.status == WorkflowStatus.FAILED]

        return {
            "total_workflows": len(self._results),
            "completed": len(completed),
            "failed": len(failed),
            "avg_steps": round(
                sum(r.steps_completed for r in self._results) / len(self._results), 1
            ),
            "avg_duration_ms": round(
                sum(r.total_duration_ms for r in self._results) / len(self._results), 0
            ),
            "avg_confidence": round(
                sum(r.confidence for r in completed) / len(completed), 2
            ) if completed else 0,
            "total_replans": sum(r.plan_versions - 1 for r in self._results),
            "checkpoints": len(self.checkpoint_mgr.list_checkpoints()),
        }
