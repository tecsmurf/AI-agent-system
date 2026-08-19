"""
System commands — help, clear, session, metrics, status.

Handles general system-level voice commands that don't involve
agent reasoning, tools, or external services.
"""

from __future__ import annotations

import logging
import platform
import time
from typing import Optional

from app.voice.router import CommandCategory, CommandDefinition

logger = logging.getLogger("agent.voice.commands.system")


def _cmd_help(match, context: dict) -> str:
    """Show available commands."""
    router = context.get("router")
    if router:
        return router.get_help()
    return (
        "Available categories: system, desktop, agent, workflow, browser, memory.\n"
        "Say 'help <category>' for specific commands."
    )


def _cmd_help_category(match, context: dict) -> str:
    """Show help for a specific category."""
    category = match.group(1).strip().lower()
    router = context.get("router")
    if router:
        from app.voice.router import CommandCategory
        cat_map = {c.value: c for c in CommandCategory}
        if category in cat_map:
            return router.get_help(cat_map[category])
    return f"Unknown category: {category}"


def _cmd_status(match, context: dict) -> str:
    """Show system status."""
    session = context.get("session")
    lines = [
        "System Status:",
        f"  Platform: {platform.system()} {platform.release()}",
        f"  Python: {platform.python_version()}",
        f"  Uptime: running",
    ]
    if session:
        lines.append(f"  Session: {session.session_id}")
        lines.append(f"  State: {session.state.value}")
    return "\n".join(lines)


def _cmd_session(match, context: dict) -> str:
    """Show current session info."""
    session = context.get("session")
    if session:
        status = session.get_status()
        lines = [f"Session {status['session_id']}:"]
        lines.append(f"  State: {status['state']}")
        lines.append(f"  Transitions: {status['transition_count']}")
        if status.get("metrics"):
            m = status["metrics"]
            lines.append(f"  TTFA: {m.get('ttfa_ms', 0)}ms")
        return "\n".join(lines)
    return "No active session."


def _cmd_metrics(match, context: dict) -> str:
    """Show performance metrics."""
    router = context.get("router")
    if router:
        status = router.get_status()
        lines = [
            "Router Metrics:",
            f"  Commands: {status['total_commands']}",
            f"  Routed: {status['total_routed']}",
            f"  Matched: {status['total_matched']}",
            f"  Missed: {status['total_missed']}",
            f"  Match rate: {status['match_rate']:.1%}",
        ]
        return "\n".join(lines)
    return "Metrics unavailable."


def _cmd_clear(match, context: dict) -> str:
    """Clear the screen."""
    import os
    os.system("cls" if platform.system() == "Windows" else "clear")
    return "Screen cleared."


def _cmd_version(match, context: dict) -> str:
    """Show version info."""
    return "Jarvis AI Agent System v2.0.0"


def _cmd_time(match, context: dict) -> str:
    """Tell the current time."""
    from datetime import datetime
    now = datetime.now()
    return f"The current time is {now.strftime('%I:%M %p on %A, %B %d, %Y')}."


def _cmd_uptime(match, context: dict) -> str:
    """Show system uptime."""
    try:
        import psutil
        boot = psutil.boot_time()
        uptime = time.time() - boot
        hours = int(uptime // 3600)
        minutes = int((uptime % 3600) // 60)
        return f"System uptime: {hours}h {minutes}m"
    except ImportError:
        return "Uptime unavailable (psutil not installed)."


# ── Command definitions ──────────────────────────────────────────

SYSTEM_COMMANDS = [
    CommandDefinition(
        name="help",
        category=CommandCategory.SYSTEM,
        patterns=[r"^help$", r"^commands$", r"^what can you do"],
        handler=_cmd_help,
        description="Show available commands",
        examples=["help", "commands", "what can you do"],
        priority=10,
    ),
    CommandDefinition(
        name="help_category",
        category=CommandCategory.SYSTEM,
        patterns=[r"^help\s+(\w+)"],
        handler=_cmd_help_category,
        description="Show help for a category",
        examples=["help desktop", "help agent"],
        priority=11,
    ),
    CommandDefinition(
        name="status",
        category=CommandCategory.SYSTEM,
        patterns=[r"^status$", r"^system status$", r"^how are you"],
        handler=_cmd_status,
        description="Show system status",
        examples=["status", "how are you"],
        priority=5,
    ),
    CommandDefinition(
        name="session",
        category=CommandCategory.SYSTEM,
        patterns=[r"^session$", r"^session info$", r"^session status$"],
        handler=_cmd_session,
        description="Show current voice session info",
        examples=["session", "session info"],
        priority=5,
    ),
    CommandDefinition(
        name="metrics",
        category=CommandCategory.SYSTEM,
        patterns=[r"^metrics$", r"^show metrics$", r"^performance$"],
        handler=_cmd_metrics,
        description="Show performance metrics",
        examples=["metrics", "performance"],
        priority=5,
    ),
    CommandDefinition(
        name="clear",
        category=CommandCategory.SYSTEM,
        patterns=[r"^clear$", r"^clear screen$", r"^cls$"],
        handler=_cmd_clear,
        description="Clear the screen",
        examples=["clear", "cls"],
        priority=5,
    ),
    CommandDefinition(
        name="version",
        category=CommandCategory.SYSTEM,
        patterns=[r"^version$", r"^what version"],
        handler=_cmd_version,
        description="Show version info",
        examples=["version"],
        priority=5,
    ),
    CommandDefinition(
        name="time",
        category=CommandCategory.SYSTEM,
        patterns=[r"^(?:what(?:'s| is) the )?time$", r"^what time is it"],
        handler=_cmd_time,
        description="Tell the current time",
        examples=["what time is it", "time"],
        priority=5,
    ),
    CommandDefinition(
        name="uptime",
        category=CommandCategory.SYSTEM,
        patterns=[r"^uptime$", r"^system uptime$"],
        handler=_cmd_uptime,
        description="Show system uptime",
        examples=["uptime"],
        priority=5,
    ),
]
