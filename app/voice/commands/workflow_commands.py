"""
Workflow commands — goal, resume, workflows.

Voice commands for workflow management: starting goals,
resuming paused workflows, and listing completed workflows.
"""

from __future__ import annotations

import logging

from app.voice.router import CommandCategory, CommandDefinition

logger = logging.getLogger("agent.voice.commands.workflow")


def _cmd_goal(match, context: dict) -> str:
    """Start autonomous workflow execution for a goal."""
    description = match.group(1).strip()
    return f"__GOAL__:{description}"


def _cmd_resume(match, context: dict) -> str:
    """Resume a paused/crashed workflow."""
    workflow_id = match.group(1).strip() if match.lastindex else ""
    if workflow_id:
        return f"__RESUME__:{workflow_id}"
    return "Please specify a workflow ID to resume."


def _cmd_list_workflows(match, context: dict) -> str:
    """List completed workflows and checkpoints."""
    return "__LIST_WORKFLOWS__"


def _cmd_pause_workflow(match, context: dict) -> str:
    """Pause the current workflow."""
    return "__PAUSE_WORKFLOW__"


def _cmd_cancel_workflow(match, context: dict) -> str:
    """Cancel the current workflow."""
    return "__CANCEL_WORKFLOW__"


def _cmd_workflow_status(match, context: dict) -> str:
    """Show current workflow status."""
    return "__WORKFLOW_STATUS__"


# ── Command definitions ──────────────────────────────────────────

WORKFLOW_COMMANDS = [
    CommandDefinition(
        name="goal",
        category=CommandCategory.WORKFLOW,
        patterns=[
            r"^goal\s+(.+)",
            r"^accomplish\s+(.+)",
            r"^achieve\s+(.+)",
            r"^work on\s+(.+)",
            r"^start (?:working on|task)\s+(.+)",
        ],
        handler=_cmd_goal,
        description="Start autonomous workflow execution",
        examples=["goal write a Python script", "work on refactoring"],
        priority=5,
    ),
    CommandDefinition(
        name="resume",
        category=CommandCategory.WORKFLOW,
        patterns=[
            r"^resume\s*(.*)",
            r"^continue workflow\s*(.*)",
        ],
        handler=_cmd_resume,
        description="Resume a paused workflow",
        examples=["resume abc123"],
        priority=5,
    ),
    CommandDefinition(
        name="list_workflows",
        category=CommandCategory.WORKFLOW,
        patterns=[
            r"^workflows$",
            r"^list workflows$",
            r"^show workflows$",
        ],
        handler=_cmd_list_workflows,
        description="List completed workflows",
        examples=["workflows"],
        priority=5,
    ),
    CommandDefinition(
        name="pause_workflow",
        category=CommandCategory.WORKFLOW,
        patterns=[
            r"^pause(?: workflow)?$",
            r"^pause (?:the )?(?:current )?(?:task|workflow)$",
        ],
        handler=_cmd_pause_workflow,
        description="Pause the current workflow",
        examples=["pause workflow", "pause"],
        priority=6,
    ),
    CommandDefinition(
        name="cancel_workflow",
        category=CommandCategory.WORKFLOW,
        patterns=[
            r"^cancel (?:the )?(?:current )?(?:task|workflow|goal)$",
            r"^abort (?:the )?(?:task|workflow)$",
        ],
        handler=_cmd_cancel_workflow,
        description="Cancel the current workflow",
        examples=["cancel workflow", "abort task"],
        priority=6,
    ),
    CommandDefinition(
        name="workflow_status",
        category=CommandCategory.WORKFLOW,
        patterns=[
            r"^workflow status$",
            r"^task status$",
            r"^progress$",
            r"^how(?:'s| is) (?:the )?(?:task|workflow|progress)",
        ],
        handler=_cmd_workflow_status,
        description="Show workflow status",
        examples=["workflow status", "progress"],
        priority=5,
    ),
]
