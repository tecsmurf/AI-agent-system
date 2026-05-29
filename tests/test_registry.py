"""
Tests for the ToolRegistry system.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.registry import ToolRegistry, Tool


def dummy_tool_fn(query: str) -> str:
    return f"Result for: {query}"


def failing_tool_fn(query: str) -> str:
    raise ValueError("Intentional failure")


class TestToolRegistry:
    """Test suite for the ToolRegistry."""

    def test_register_and_get(self):
        registry = ToolRegistry()
        tool = Tool("test", dummy_tool_fn, "A test tool", "utility")
        registry.register(tool)

        assert "test" in registry
        assert registry.get("test") is not None
        assert registry.get("test").name == "test"

    def test_list_tools(self):
        registry = ToolRegistry()
        registry.register(Tool("a", dummy_tool_fn, "Tool A"))
        registry.register(Tool("b", dummy_tool_fn, "Tool B"))

        tools = registry.list_tools()
        assert len(tools) == 2
        names = [t.name for t in tools]
        assert "a" in names
        assert "b" in names

    def test_execute_success(self):
        registry = ToolRegistry()
        registry.register(Tool("test", dummy_tool_fn, "Test tool"))

        result = registry.execute("test", "hello")
        assert result.success is True
        assert result.result == "Result for: hello"
        assert result.latency_ms >= 0

    def test_execute_failure(self):
        registry = ToolRegistry()
        registry.register(Tool("fail", failing_tool_fn, "Failing tool"))

        result = registry.execute("fail", "hello")
        assert result.success is False
        assert "Intentional failure" in result.error

    def test_execute_missing_tool(self):
        registry = ToolRegistry()
        result = registry.execute("nonexistent", "hello")
        assert result.success is False
        assert "not registered" in result.error

    def test_get_tools_prompt(self):
        registry = ToolRegistry()
        registry.register(Tool("search", dummy_tool_fn, "Search for info"))
        registry.register(Tool("answer", dummy_tool_fn, "Answer questions"))

        prompt = registry.get_tools_prompt()
        assert "search" in prompt
        assert "answer" in prompt
        assert "Search for info" in prompt

    def test_len_and_contains(self):
        registry = ToolRegistry()
        assert len(registry) == 0
        assert "test" not in registry

        registry.register(Tool("test", dummy_tool_fn, "Test"))
        assert len(registry) == 1
        assert "test" in registry
