"""
Workflow Models — Data structures for autonomous execution.

Defines the core models for goals, workflow steps, plans,
checkpoints, and workflow state tracking.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional, Any
from enum import Enum

from pydantic import BaseModel, Field


class WorkflowStatus(str, Enum):
    """Lifecycle states for a workflow."""
    PENDING = "pending"
    PLANNING = "planning"
    RUNNING = "running"
    PAUSED = "paused"
    REFLECTING = "reflecting"
    REPLANNING = "replanning"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepStatus(str, Enum):
    """Lifecycle states for a workflow step."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class WorkflowStep(BaseModel):
    """A single executable step in a workflow plan."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    step_number: int
    action: str  # tool name, agent role, or operation type
    description: str  # human-readable description
    query: str  # the input for this step
    depends_on: list[int] = Field(default_factory=list)  # step numbers this depends on
    status: StepStatus = StepStatus.PENDING
    result: Optional[str] = None
    error: Optional[str] = None
    agent_used: Optional[str] = None
    confidence: float = 0.0
    duration_ms: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 2
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_done(self) -> bool:
        return self.status in (StepStatus.COMPLETED, StepStatus.FAILED, StepStatus.SKIPPED)


class WorkflowPlan(BaseModel):
    """A complete execution plan for a workflow goal."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    goal: str
    steps: list[WorkflowStep] = Field(default_factory=list)
    version: int = 1  # incremented on re-planning
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def total_steps(self) -> int:
        return len(self.steps)

    @property
    def completed_steps(self) -> int:
        return sum(1 for s in self.steps if s.status == StepStatus.COMPLETED)

    @property
    def progress(self) -> float:
        if not self.steps:
            return 0.0
        return self.completed_steps / self.total_steps


class WorkflowGoal(BaseModel):
    """A high-level goal submitted for autonomous execution."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    description: str
    context: str = ""
    priority: int = 5  # 1=highest, 10=lowest
    max_steps: int = 10
    max_retries: int = 3
    timeout_seconds: int = 300
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Checkpoint(BaseModel):
    """A serializable snapshot of workflow state for crash recovery."""
    workflow_id: str
    goal: str
    plan_version: int
    current_step: int
    status: WorkflowStatus
    step_results: dict[int, str] = Field(default_factory=dict)  # step_num -> result
    step_statuses: dict[int, str] = Field(default_factory=dict)  # step_num -> status
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    plan_json: Optional[str] = None  # serialized plan


class WorkflowResult(BaseModel):
    """The final output of a completed workflow."""
    workflow_id: str
    goal: str
    status: WorkflowStatus
    final_response: str = ""
    steps_completed: int = 0
    steps_total: int = 0
    plan_versions: int = 1
    total_duration_ms: float = 0.0
    confidence: float = 0.0
    step_summaries: list[dict] = Field(default_factory=list)
    error: Optional[str] = None
