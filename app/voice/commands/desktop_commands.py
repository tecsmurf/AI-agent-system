"""
Desktop commands — launch, screenshot, sysinfo, windows, clipboard.

Voice commands for desktop automation, app launching, and system operations.
Delegates to existing desktop automation modules.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.voice.router import CommandCategory, CommandDefinition

logger = logging.getLogger("agent.voice.commands.desktop")


def _cmd_launch(match, context: dict) -> str:
    """Launch an application."""
    app_name = match.group(1).strip()
    try:
        from app.desktop.automation import AppLauncher
        launcher = AppLauncher()
        result = launcher.launch_app(app_name)
        if result:
            return f"Launching {app_name}."
        return f"I couldn't find an application called '{app_name}'."
    except Exception as e:
        return f"Failed to launch {app_name}: {e}"


def _cmd_screenshot(match, context: dict) -> str:
    """Take a screenshot."""
    try:
        from app.desktop.automation import ScreenCapture
        capture = ScreenCapture()
        path = capture.take_screenshot()
        if path:
            return f"Screenshot saved to {path}."
        return "Screenshot captured."
    except Exception as e:
        return f"Screenshot failed: {e}"


def _cmd_sysinfo(match, context: dict) -> str:
    """Show system information."""
    try:
        from app.desktop.system_info import SystemMonitor
        monitor = SystemMonitor()
        report = monitor.get_full_report()
        lines = ["System Information:"]
        for key, value in report.items():
            if isinstance(value, dict):
                lines.append(f"  {key}:")
                for k, v in value.items():
                    lines.append(f"    {k}: {v}")
            else:
                lines.append(f"  {key}: {value}")
        return "\n".join(lines)
    except Exception as e:
        return f"System info unavailable: {e}"


def _cmd_windows(match, context: dict) -> str:
    """List open windows."""
    try:
        from app.desktop.windows import WindowManager
        manager = WindowManager()
        windows = manager.get_open_windows()
        if windows:
            lines = [f"Open windows ({len(windows)}):"]
            for w in windows[:15]:
                title = w.get("title", "Untitled")
                if title.strip():
                    lines.append(f"  • {title}")
            return "\n".join(lines)
        return "No windows found."
    except Exception as e:
        return f"Window list unavailable: {e}"


def _cmd_focus_window(match, context: dict) -> str:
    """Focus a specific window."""
    window_name = match.group(1).strip()
    try:
        from app.desktop.windows import WindowManager
        manager = WindowManager()
        result = manager.focus_window(window_name)
        if result:
            return f"Focused window: {window_name}"
        return f"Couldn't find window: {window_name}"
    except Exception as e:
        return f"Focus failed: {e}"


def _cmd_clipboard_read(match, context: dict) -> str:
    """Read clipboard contents."""
    try:
        from app.desktop.clipboard import ClipboardManager
        manager = ClipboardManager()
        content = manager.get_text()
        if content:
            preview = content[:200]
            return f"Clipboard content:\n{preview}"
        return "Clipboard is empty."
    except Exception as e:
        return f"Clipboard read failed: {e}"


def _cmd_clipboard_copy(match, context: dict) -> str:
    """Copy text to clipboard."""
    text = match.group(1).strip()
    try:
        from app.desktop.clipboard import ClipboardManager
        manager = ClipboardManager()
        manager.set_text(text)
        return f"Copied to clipboard: '{text[:50]}'"
    except Exception as e:
        return f"Clipboard copy failed: {e}"


def _cmd_type_text(match, context: dict) -> str:
    """Type text using keyboard automation."""
    text = match.group(1).strip()
    try:
        from app.desktop.automation import KeyboardController
        kb = KeyboardController()
        kb.type_text(text)
        return f"Typed: '{text[:50]}'"
    except Exception as e:
        return f"Typing failed: {e}"


# ── Command definitions ──────────────────────────────────────────

DESKTOP_COMMANDS = [
    CommandDefinition(
        name="launch",
        category=CommandCategory.DESKTOP,
        patterns=[
            r"(?:open|launch|start|run)\s+(.+)",
        ],
        handler=_cmd_launch,
        description="Launch an application",
        examples=["open chrome", "launch notepad", "start spotify"],
        priority=8,
        risk_level="low",
    ),
    CommandDefinition(
        name="screenshot",
        category=CommandCategory.DESKTOP,
        patterns=[
            r"(?:take a |grab a )?screenshot",
            r"capture (?:the )?screen",
            r"screen capture",
        ],
        handler=_cmd_screenshot,
        description="Take a screenshot",
        examples=["take a screenshot", "capture the screen"],
        priority=5,
    ),
    CommandDefinition(
        name="sysinfo",
        category=CommandCategory.DESKTOP,
        patterns=[
            r"^sys(?:tem)?\s*info$",
            r"^system (?:information|status)$",
            r"^cpu|^ram|^battery|^disk",
        ],
        handler=_cmd_sysinfo,
        description="Show system information",
        examples=["sysinfo", "system info", "cpu"],
        priority=5,
    ),
    CommandDefinition(
        name="windows",
        category=CommandCategory.DESKTOP,
        patterns=[
            r"^(?:list |show )?windows$",
            r"^open windows$",
            r"^what(?:'s| is) open",
        ],
        handler=_cmd_windows,
        description="List open windows",
        examples=["windows", "what's open"],
        priority=5,
    ),
    CommandDefinition(
        name="focus_window",
        category=CommandCategory.DESKTOP,
        patterns=[
            r"^focus\s+(.+)",
            r"^switch to\s+(.+)",
            r"^go to\s+(.+)\s+window",
        ],
        handler=_cmd_focus_window,
        description="Focus a specific window",
        examples=["focus Chrome", "switch to VS Code"],
        priority=6,
    ),
    CommandDefinition(
        name="clipboard_read",
        category=CommandCategory.DESKTOP,
        patterns=[
            r"^(?:read |show |what(?:'s| is) (?:in |on )?(?:the )?)clipboard",
            r"^paste",
        ],
        handler=_cmd_clipboard_read,
        description="Read clipboard contents",
        examples=["read clipboard", "what's in clipboard"],
        priority=5,
    ),
    CommandDefinition(
        name="clipboard_copy",
        category=CommandCategory.DESKTOP,
        patterns=[
            r"^copy\s+(.+?)(?:\s+to\s+clipboard)?$",
        ],
        handler=_cmd_clipboard_copy,
        description="Copy text to clipboard",
        examples=["copy hello world"],
        priority=5,
    ),
    CommandDefinition(
        name="type_text",
        category=CommandCategory.DESKTOP,
        patterns=[
            r"^type\s+(.+)",
        ],
        handler=_cmd_type_text,
        description="Type text using keyboard",
        examples=["type hello world"],
        priority=5,
        risk_level="low",
    ),
]
