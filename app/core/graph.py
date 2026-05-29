"""
ExecutionGraph — Reasoning visualization system.

Renders the agent's execution flow as a visual graph,
useful for debugging, demos, and observability.
"""

from __future__ import annotations

import logging
from rich.console import Console
from rich.tree import Tree
from rich.panel import Panel
from rich import box

logger = logging.getLogger("agent.graph")


class ExecutionGraph:
    """Visualizes the agent's reasoning chain as a Rich tree."""

    def __init__(self, console: Console | None = None):
        self.console = console or Console()
        self._nodes: list[dict] = []

    def add_node(self, action: str, detail: str, **meta) -> None:
        self._nodes.append({"action": action, "detail": detail, **meta})

    def render(self, query: str) -> None:
        """Render the execution graph to the console."""
        tree = Tree(
            f"[bold #a855f7]Query:[/] [white]{query}[/]",
            guide_style="#6b7280",
        )

        state_icons = {
            "preprocess": "🔧", "context": "📚", "plan": "📋",
            "decide": "🧠", "execute": "⚙️", "validate": "✅",
            "reflect": "🪞", "retry": "🔄", "refine": "✏️",
            "memory_recall": "💾", "fallback": "🔀",
            "clarification": "❓", "error": "❌",
        }

        state_colors = {
            "preprocess": "#06b6d4", "context": "#06b6d4",
            "plan": "#a855f7", "decide": "#8b5cf6",
            "execute": "#f59e0b", "validate": "#22c55e",
            "reflect": "#8b5cf6", "retry": "#f59e0b",
            "error": "#ef4444", "fallback": "#f59e0b",
        }

        for node in self._nodes:
            action = node["action"]
            detail = node["detail"][:80]
            icon = state_icons.get(action, "•")
            color = state_colors.get(action, "#6b7280")

            label = f"{icon} [{color}]{action}[/]: [white]{detail}[/]"
            if "latency_ms" in node:
                label += f" [{color}]({node['latency_ms']:.0f}ms)[/]"

            tree.add(label)

        self.console.print(Panel(
            tree,
            title="[bold #a855f7]Execution Graph[/]",
            border_style="#a855f7",
            box=box.ROUNDED,
            padding=(1, 2),
        ))

    def clear(self) -> None:
        self._nodes.clear()

    def to_mermaid(self, query: str) -> str:
        """Export the graph as a Mermaid diagram string."""
        lines = ["graph TD"]
        lines.append(f'    Q["Query: {query[:40]}"]')
        prev = "Q"
        for i, node in enumerate(self._nodes):
            nid = f"N{i}"
            label = f"{node['action']}: {node['detail'][:30]}"
            lines.append(f'    {nid}["{label}"]')
            lines.append(f"    {prev} --> {nid}")
            prev = nid
        return "\n".join(lines)
