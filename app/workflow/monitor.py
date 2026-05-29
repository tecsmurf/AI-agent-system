"""
ExecutionMonitor — Real-time workflow tracking and event logging.

Observes workflow execution, logs step transitions, emits events,
and maintains a live view of workflow progress.
"""

from __future__ import annotations

import time
import logging
from typing import Optional
from datetime import datetime, timezone

from app.workflow.models import WorkflowPlan, WorkflowStep, WorkflowStatus, StepStatus
from app.core.events import EventBus, Event

logger = logging.getLogger("agent.workflow.monitor")


class WorkflowStartedEvent(Event):
    """Emitted when a workflow begins execution."""
    event_type: str = "workflow_started"
    workflow_id: str = ""
    goal: str = ""
    total_steps: int = 0


class WorkflowStepEvent(Event):
    """Emitted when a workflow step starts/completes."""
    event_type: str = "workflow_step"
    workflow_id: str = ""
    step_number: int = 0
    action: str = ""
    status: str = ""
    duration_ms: float = 0.0


class WorkflowCompletedEvent(Event):
    """Emitted when a workflow finishes."""
    event_type: str = "workflow_completed"
    workflow_id: str = ""
    status: str = ""
    steps_completed: int = 0
    total_duration_ms: float = 0.0


class ExecutionMonitor:
    """
    Monitors and logs workflow execution progress.

    Features:
      - Step-by-step progress tracking
      - Event emission for each state change
      - Duration tracking per step and total
      - Execution history for debugging
    """

    def __init__(self, event_bus: EventBus = None):
        self.event_bus = event_bus or EventBus()
        self._active_workflows: dict[str, dict] = {}
        self._history: list[dict] = []

    def start_workflow(self, workflow_id: str, goal: str, plan: WorkflowPlan) -> None:
        """Register a workflow as active and emit start event."""
        self._active_workflows[workflow_id] = {
            "goal": goal,
            "plan": plan,
            "status": WorkflowStatus.RUNNING,
            "started_at": time.time(),
            "current_step": 0,
        }

        self.event_bus.emit(WorkflowStartedEvent(
            workflow_id=workflow_id,
            goal=goal[:100],
            total_steps=plan.total_steps,
        ))
        logger.info(f"Workflow started: {workflow_id} — '{goal[:50]}' ({plan.total_steps} steps)")

    def step_started(self, workflow_id: str, step: WorkflowStep) -> None:
        """Log that a step has begun execution."""
        if workflow_id in self._active_workflows:
            self._active_workflows[workflow_id]["current_step"] = step.step_number

        self.event_bus.emit(WorkflowStepEvent(
            workflow_id=workflow_id,
            step_number=step.step_number,
            action=step.action,
            status="started",
        ))
        logger.info(f"  Step {step.step_number}: {step.action} — {step.description[:50]}")

    def step_completed(self, workflow_id: str, step: WorkflowStep) -> None:
        """Log that a step has completed."""
        self.event_bus.emit(WorkflowStepEvent(
            workflow_id=workflow_id,
            step_number=step.step_number,
            action=step.action,
            status=step.status.value,
            duration_ms=step.duration_ms,
        ))

        status_icon = "✓" if step.status == StepStatus.COMPLETED else "✗"
        logger.info(
            f"  Step {step.step_number} {status_icon}: "
            f"{step.action} ({step.duration_ms:.0f}ms, conf={step.confidence:.0%})"
        )

    def complete_workflow(self, workflow_id: str, status: WorkflowStatus,
                          steps_completed: int) -> None:
        """Mark a workflow as complete and emit event."""
        info = self._active_workflows.pop(workflow_id, {})
        started = info.get("started_at", time.time())
        total_ms = (time.time() - started) * 1000

        self.event_bus.emit(WorkflowCompletedEvent(
            workflow_id=workflow_id,
            status=status.value,
            steps_completed=steps_completed,
            total_duration_ms=total_ms,
        ))

        self._history.append({
            "workflow_id": workflow_id,
            "goal": info.get("goal", ""),
            "status": status.value,
            "steps_completed": steps_completed,
            "duration_ms": total_ms,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })

        icon = "✅" if status == WorkflowStatus.COMPLETED else "❌"
        logger.info(f"Workflow {icon} {workflow_id}: {status.value} ({total_ms:.0f}ms)")

    def get_active(self) -> list[dict]:
        """List currently active workflows."""
        return [
            {
                "id": wid,
                "goal": info["goal"][:60],
                "status": info["status"].value,
                "current_step": info["current_step"],
            }
            for wid, info in self._active_workflows.items()
        ]

    def get_history(self, limit: int = 10) -> list[dict]:
        """Get recent workflow execution history."""
        return self._history[-limit:]
