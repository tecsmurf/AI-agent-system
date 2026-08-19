"""
VoiceIntentRouter — Modular command routing for voice commands.

Provides a category-based dispatch system that routes voice commands
to appropriate handler modules. VoiceCommander delegates to this router
while remaining the public compatibility entrypoint.

Architecture:
    VoiceCommander (public API, preserved)
        ↓
    VoiceIntentRouter (dispatch engine)
        ↓
    CommandRegistry (handler lookup)
        ↓
    ┌──────────┬──────────┬──────────┬──────────┬──────────┐
    System   Desktop   Agent    Workflow  Browser   Memory
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional, Any

logger = logging.getLogger("agent.voice.router")


class CommandCategory(Enum):
    """Categories of voice commands."""
    SYSTEM = "system"
    DESKTOP = "desktop"
    AGENT = "agent"
    WORKFLOW = "workflow"
    BROWSER = "browser"
    MEMORY = "memory"
    MODEL = "model"
    COGNITIVE = "cognitive"
    UTILITY = "utility"
    MULTI_AGENT = "multi_agent"
    UNKNOWN = "unknown"


@dataclass
class CommandDefinition:
    """Definition of a registered command."""
    name: str                                    # Unique command name
    category: CommandCategory                    # Command category
    patterns: list[str]                          # Regex patterns to match
    handler: Callable[..., str]                  # Handler function
    description: str = ""                        # Human-readable description
    examples: list[str] = field(default_factory=list)  # Example utterances
    priority: int = 0                            # Higher = matched first
    requires_confirmation: bool = False          # Needs user confirmation
    risk_level: str = "safe"                     # safe/low/medium/high/critical

    def __post_init__(self):
        # Pre-compile patterns
        self._compiled = [
            re.compile(p, re.IGNORECASE) for p in self.patterns
        ]

    def match(self, text: str) -> Optional[re.Match]:
        """Try to match text against all patterns."""
        for pattern in self._compiled:
            m = pattern.search(text)
            if m:
                return m
        return None


@dataclass
class RouteResult:
    """Result of routing a voice command."""
    matched: bool
    command: Optional[CommandDefinition] = None
    match_obj: Optional[re.Match] = None
    response: str = ""
    category: CommandCategory = CommandCategory.UNKNOWN
    latency_ms: float = 0.0
    error: Optional[str] = None


class CommandRegistry:
    """
    Registry of all voice commands organized by category.

    Commands are stored with their patterns, handlers, and metadata.
    Supports dynamic registration and lookup by category.
    """

    def __init__(self):
        self._commands: dict[str, CommandDefinition] = {}
        self._by_category: dict[CommandCategory, list[CommandDefinition]] = {
            cat: [] for cat in CommandCategory
        }

    def register(self, command: CommandDefinition):
        """Register a command definition."""
        self._commands[command.name] = command
        self._by_category[command.category].append(command)
        logger.debug(
            f"Registered command: {command.name} "
            f"(category={command.category.value}, "
            f"patterns={len(command.patterns)})"
        )

    def unregister(self, name: str):
        """Unregister a command by name."""
        if name in self._commands:
            cmd = self._commands.pop(name)
            self._by_category[cmd.category] = [
                c for c in self._by_category[cmd.category] if c.name != name
            ]

    def get(self, name: str) -> Optional[CommandDefinition]:
        """Get a command by name."""
        return self._commands.get(name)

    def get_by_category(self, category: CommandCategory) -> list[CommandDefinition]:
        """Get all commands in a category."""
        return self._by_category.get(category, [])

    def all_commands(self) -> list[CommandDefinition]:
        """Get all registered commands, sorted by priority (highest first)."""
        return sorted(
            self._commands.values(),
            key=lambda c: c.priority,
            reverse=True,
        )

    @property
    def count(self) -> int:
        return len(self._commands)

    def list_categories(self) -> dict[str, int]:
        """Return category names with command counts."""
        return {
            cat.value: len(cmds)
            for cat, cmds in self._by_category.items()
            if cmds
        }


class VoiceIntentRouter:
    """
    Routes voice commands to appropriate handlers.

    Matches incoming text against registered command patterns
    and dispatches to the corresponding handler function.

    Usage:
        router = VoiceIntentRouter()

        # Register commands from modules
        router.register_module(system_commands)
        router.register_module(desktop_commands)

        # Route a command
        result = router.route("open chrome")
        if result.matched:
            print(result.response)
    """

    def __init__(self):
        self.registry = CommandRegistry()
        self._fallback_handler: Optional[Callable[[str], str]] = None
        self._pre_hooks: list[Callable[[str], Optional[str]]] = []
        self._post_hooks: list[Callable[[RouteResult], None]] = []
        self._route_count: int = 0
        self._match_count: int = 0
        self._miss_count: int = 0
        self._category_stats: dict[str, int] = {}

        logger.info("VoiceIntentRouter initialized")

    def register_command(self, command: CommandDefinition):
        """Register a single command."""
        self.registry.register(command)

    def register_commands(self, commands: list[CommandDefinition]):
        """Register multiple commands at once."""
        for cmd in commands:
            self.registry.register(cmd)

    def set_fallback(self, handler: Callable[[str], str]):
        """Set the fallback handler for unmatched commands."""
        self._fallback_handler = handler

    def add_pre_hook(self, hook: Callable[[str], Optional[str]]):
        """
        Add a pre-routing hook.

        Hook receives the input text and can:
            - Return None to continue routing
            - Return a string to short-circuit with that response
        """
        self._pre_hooks.append(hook)

    def add_post_hook(self, hook: Callable[[RouteResult], None]):
        """Add a post-routing hook for logging, metrics, etc."""
        self._post_hooks.append(hook)

    def route(self, text: str, context: Optional[dict] = None) -> RouteResult:
        """
        Route a voice command to its handler.

        Args:
            text: The voice command text.
            context: Optional context (session info, user, etc.)

        Returns:
            RouteResult with the matched command and response.
        """
        start = time.time()
        self._route_count += 1

        if not text or not text.strip():
            return RouteResult(matched=False, response="No command received.")

        # Run pre-hooks
        for hook in self._pre_hooks:
            try:
                result = hook(text)
                if result is not None:
                    return RouteResult(
                        matched=True,
                        response=result,
                        latency_ms=(time.time() - start) * 1000,
                    )
            except Exception as e:
                logger.error(f"Pre-hook error: {e}")

        # Try matching against all registered commands
        for command in self.registry.all_commands():
            match = command.match(text)
            if match:
                self._match_count += 1
                cat = command.category.value
                self._category_stats[cat] = self._category_stats.get(cat, 0) + 1

                try:
                    # Call handler with match groups
                    response = command.handler(match, context or {})
                    result = RouteResult(
                        matched=True,
                        command=command,
                        match_obj=match,
                        response=response,
                        category=command.category,
                        latency_ms=(time.time() - start) * 1000,
                    )
                except Exception as e:
                    logger.error(f"Command handler error [{command.name}]: {e}")
                    result = RouteResult(
                        matched=True,
                        command=command,
                        response=f"Error executing command: {e}",
                        category=command.category,
                        error=str(e),
                        latency_ms=(time.time() - start) * 1000,
                    )

                # Run post-hooks
                for hook in self._post_hooks:
                    try:
                        hook(result)
                    except Exception:
                        pass

                return result

        # No match — try fallback
        self._miss_count += 1
        if self._fallback_handler:
            try:
                response = self._fallback_handler(text)
                return RouteResult(
                    matched=True,
                    response=response,
                    category=CommandCategory.UNKNOWN,
                    latency_ms=(time.time() - start) * 1000,
                )
            except Exception as e:
                return RouteResult(
                    matched=False,
                    response=f"Fallback error: {e}",
                    error=str(e),
                    latency_ms=(time.time() - start) * 1000,
                )

        return RouteResult(
            matched=False,
            response="I didn't understand that command.",
            latency_ms=(time.time() - start) * 1000,
        )

    def get_status(self) -> dict:
        """Return router statistics."""
        return {
            "total_commands": self.registry.count,
            "categories": self.registry.list_categories(),
            "total_routed": self._route_count,
            "total_matched": self._match_count,
            "total_missed": self._miss_count,
            "match_rate": (
                round(self._match_count / max(1, self._route_count), 3)
            ),
            "category_stats": dict(self._category_stats),
        }

    def get_help(self, category: Optional[CommandCategory] = None) -> str:
        """Generate help text for commands."""
        lines = []

        if category:
            commands = self.registry.get_by_category(category)
            lines.append(f"── {category.value.upper()} Commands ──")
        else:
            commands = self.registry.all_commands()
            lines.append("── All Voice Commands ──")

        for cmd in commands:
            desc = cmd.description or cmd.name
            examples = ", ".join(cmd.examples[:2]) if cmd.examples else ""
            line = f"  {cmd.name}: {desc}"
            if examples:
                line += f" (e.g., {examples})"
            lines.append(line)

        return "\n".join(lines)
