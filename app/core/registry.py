"""
ToolRegistry — Dynamic tool registration, discovery, and execution.

Replaces the hardcoded tool dict with a scalable registry pattern.
Tools can be registered via decorator or direct method call.
"""

from __future__ import annotations

import time
import logging
from typing import Callable, Optional

from app.models import ToolMetadata, ToolResult

logger = logging.getLogger("agent.registry")


class Tool:
    """Base tool class with metadata, safety flags, and execution wrapping."""

    def __init__(
        self,
        name: str,
        function: Callable,
        description: str = "",
        category: str = "general",
        requires_confirmation: bool = False,
        dangerous: bool = False,
    ):
        self.name = name
        self.function = function
        self.description = description
        self.category = category
        self.requires_confirmation = requires_confirmation
        self.dangerous = dangerous

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name=self.name,
            description=self.description,
            category=self.category,
            requires_confirmation=self.requires_confirmation,
            dangerous=self.dangerous,
        )

    def execute(self, query: str, **kwargs) -> ToolResult:
        """Execute the tool with timing and error handling."""
        start = time.perf_counter()
        try:
            result = self.function(query, **kwargs)
            latency = (time.perf_counter() - start) * 1000
            logger.info(
                f"Tool '{self.name}' executed in {latency:.1f}ms | query='{query[:60]}'"
            )
            return ToolResult(
                tool_name=self.name,
                query=query,
                result=str(result),
                success=True,
                latency_ms=round(latency, 1),
            )
        except Exception as e:
            latency = (time.perf_counter() - start) * 1000
            logger.error(f"Tool '{self.name}' failed: {e}")
            return ToolResult(
                tool_name=self.name,
                query=query,
                result="",
                success=False,
                latency_ms=round(latency, 1),
                error=str(e),
            )


class ToolRegistry:
    """
    Central registry for all agent tools.

    Supports:
      - Dynamic registration
      - Tool discovery
      - Auto-generated LLM prompt descriptions
      - Execution with built-in timing and error handling
    """

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Register a tool in the registry."""
        if tool.name in self._tools:
            logger.warning(f"Overwriting existing tool: '{tool.name}'")
        self._tools[tool.name] = tool
        logger.info(f"Registered tool: '{tool.name}' [{tool.category}]")

    def get(self, name: str) -> Optional[Tool]:
        """Get a tool by name."""
        return self._tools.get(name)

    def list_tools(self) -> list[ToolMetadata]:
        """List metadata for all registered tools."""
        return [tool.metadata for tool in self._tools.values()]

    def get_tool_names(self) -> list[str]:
        """Get all registered tool names."""
        return list(self._tools.keys())

    def get_tools_prompt(self) -> str:
        """
        Auto-generate a tool description block for LLM prompts.

        This ensures the LLM always sees the current set of available tools
        without manual prompt maintenance.
        """
        lines = []
        for tool in self._tools.values():
            lines.append(f"- {tool.name} → {tool.description}")
        return "\n".join(lines)

    def execute(self, name: str, query: str) -> ToolResult:
        """Execute a tool by name with full wrapping."""
        tool = self._tools.get(name)
        if not tool:
            logger.error(f"Tool not found: '{name}'")
            return ToolResult(
                tool_name=name,
                query=query,
                result="",
                success=False,
                error=f"Tool '{name}' is not registered.",
            )
        return tool.execute(query)

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    def __len__(self) -> int:
        return len(self._tools)

    def __repr__(self) -> str:
        tools = ", ".join(self._tools.keys())
        return f"ToolRegistry([{tools}])"
