"""
Example Plugin — Demonstrates how to create a plugin for the agent system.

Plugin Convention:
  1. Define PLUGIN_META dict with name, version, author, description
  2. Define a register(registry) function that registers tools
"""

from app.core.registry import Tool

PLUGIN_META = {
    "name": "example_plugin",
    "version": "1.0.0",
    "author": "AI Agent System",
    "description": "Example plugin demonstrating the plugin interface",
}


def _hello_world(query: str) -> str:
    """A simple hello world tool for testing plugins."""
    name = query.replace("hello", "").replace("greet", "").strip() or "World"
    return f"Hello, {name}! This response came from the example plugin."


def register(registry):
    """Register this plugin's tools with the agent's registry."""
    registry.register(Tool(
        name="greet",
        function=_hello_world,
        description="Greets the user (example plugin tool)",
        category="utility",
    ))
