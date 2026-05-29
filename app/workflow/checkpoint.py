"""
CheckpointManager — Workflow state persistence for crash recovery.

Saves workflow state to JSON files so that interrupted or crashed
workflows can be resumed from the last checkpoint.
"""

from __future__ import annotations

import json
import os
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.workflow.models import (
    Checkpoint, WorkflowPlan, WorkflowStep, WorkflowStatus, StepStatus,
)

logger = logging.getLogger("agent.workflow.checkpoint")

CHECKPOINT_DIR = os.path.join("data", "workflow", "checkpoints")


class CheckpointManager:
    """
    Manages workflow checkpoints for crash recovery.

    Features:
      - Save checkpoint after each step completes
      - Restore workflow state from last checkpoint
      - List all available checkpoints
      - Clean up old checkpoints
    """

    def __init__(self, checkpoint_dir: str = CHECKPOINT_DIR):
        self._dir = checkpoint_dir
        os.makedirs(self._dir, exist_ok=True)

    def save(self, workflow_id: str, goal: str, plan: WorkflowPlan,
             current_step: int, status: WorkflowStatus) -> str:
        """Save a checkpoint of the current workflow state."""
        step_results = {}
        step_statuses = {}
        for step in plan.steps:
            step_statuses[step.step_number] = step.status.value
            if step.result:
                step_results[step.step_number] = step.result[:500]  # truncate

        checkpoint = Checkpoint(
            workflow_id=workflow_id,
            goal=goal,
            plan_version=plan.version,
            current_step=current_step,
            status=status,
            step_results=step_results,
            step_statuses=step_statuses,
            plan_json=plan.model_dump_json(),
        )

        filepath = os.path.join(self._dir, f"{workflow_id}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(checkpoint.model_dump_json(indent=2))

        logger.debug(f"Checkpoint saved: {workflow_id} (step {current_step})")
        return filepath

    def load(self, workflow_id: str) -> Optional[Checkpoint]:
        """Load a checkpoint by workflow ID."""
        filepath = os.path.join(self._dir, f"{workflow_id}.json")
        if not os.path.exists(filepath):
            logger.warning(f"No checkpoint found for: {workflow_id}")
            return None

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            checkpoint = Checkpoint(**data)
            logger.info(f"Checkpoint loaded: {workflow_id} (step {checkpoint.current_step})")
            return checkpoint
        except Exception as e:
            logger.error(f"Failed to load checkpoint {workflow_id}: {e}")
            return None

    def restore_plan(self, checkpoint: Checkpoint) -> Optional[WorkflowPlan]:
        """Restore a WorkflowPlan from a checkpoint's serialized data."""
        if not checkpoint.plan_json:
            return None

        try:
            plan = WorkflowPlan.model_validate_json(checkpoint.plan_json)

            # Restore step statuses from checkpoint
            for step in plan.steps:
                stored = checkpoint.step_statuses.get(str(step.step_number))
                if stored:
                    step.status = StepStatus(stored)
                stored_result = checkpoint.step_results.get(str(step.step_number))
                if stored_result:
                    step.result = stored_result

            return plan
        except Exception as e:
            logger.error(f"Failed to restore plan: {e}")
            return None

    def list_checkpoints(self) -> list[dict]:
        """List all available checkpoints with summary info."""
        checkpoints = []
        for filename in os.listdir(self._dir):
            if filename.endswith(".json"):
                filepath = os.path.join(self._dir, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    checkpoints.append({
                        "workflow_id": data.get("workflow_id", "?"),
                        "goal": data.get("goal", "?")[:60],
                        "status": data.get("status", "?"),
                        "step": data.get("current_step", 0),
                        "created_at": data.get("created_at", ""),
                    })
                except Exception:
                    continue

        return sorted(checkpoints, key=lambda c: c.get("created_at", ""), reverse=True)

    def delete(self, workflow_id: str) -> bool:
        """Delete a checkpoint."""
        filepath = os.path.join(self._dir, f"{workflow_id}.json")
        if os.path.exists(filepath):
            os.remove(filepath)
            logger.info(f"Checkpoint deleted: {workflow_id}")
            return True
        return False

    def cleanup(self, max_age_days: int = 7) -> int:
        """Remove checkpoints older than max_age_days."""
        now = datetime.now(timezone.utc)
        removed = 0
        for filename in os.listdir(self._dir):
            if not filename.endswith(".json"):
                continue
            filepath = os.path.join(self._dir, filename)
            try:
                mtime = datetime.fromtimestamp(os.path.getmtime(filepath), tz=timezone.utc)
                if (now - mtime).days > max_age_days:
                    os.remove(filepath)
                    removed += 1
            except Exception:
                continue
        if removed:
            logger.info(f"Cleaned up {removed} old checkpoints")
        return removed
