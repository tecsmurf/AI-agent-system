"""
PluginSystem — Dynamic tool and extension loading.

Enables external tools to be registered as plugins that are
discovered and loaded automatically at startup.
"""

from __future__ import annotations

import os
import importlib
import importlib.util
import logging
from typing import Callable, Optional

from app.core.registry import ToolRegistry, Tool

logger = logging.getLogger("agent.plugins")


class PluginMetadata:
    """Metadata for a loaded plugin."""

    def __init__(self, name: str, version: str, author: str, description: str):
        self.name = name
        self.version = version
        self.author = author
        self.description = description

    def __repr__(self) -> str:
        return f"Plugin({self.name} v{self.version})"


class PluginManager:
    """
    Discovers and loads tool plugins from a plugins directory.

    Plugin conventions:
      - Each plugin is a .py file in the plugins/ directory
      - Must define a `register(registry)` function
      - Optionally defines PLUGIN_META dict with name, version, author, description
    """

    def __init__(self, plugins_dir: str | None = None):
        self.plugins_dir = plugins_dir or os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
        )
        self._loaded: list[PluginMetadata] = []

    def discover(self) -> list[str]:
        """Discover available plugin files."""
        if not os.path.exists(self.plugins_dir):
            return []

        plugins = []
        for filename in os.listdir(self.plugins_dir):
            if (
                filename.endswith(".py")
                and not filename.startswith("_")
                and filename not in ("__init__.py", "loader.py")
            ):
                plugins.append(filename[:-3])  # Remove .py

        logger.info(f"Discovered {len(plugins)} plugins: {plugins}")
        return plugins

    def load_all(self, registry: ToolRegistry) -> int:
        """
        Load all discovered plugins and register their tools.

        Returns the number of plugins successfully loaded.
        """
        loaded = 0
        for name in self.discover():
            try:
                self._load_plugin(name, registry)
                loaded += 1
            except Exception as e:
                logger.error(f"Failed to load plugin '{name}': {e}")

        logger.info(f"Loaded {loaded} plugins")
        return loaded

    def _load_plugin(self, name: str, registry: ToolRegistry) -> None:
        """Load a single plugin module and call its register function."""
        filepath = os.path.join(self.plugins_dir, f"{name}.py")
        spec = importlib.util.spec_from_file_location(f"plugins.{name}", filepath)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load plugin spec: {name}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Extract metadata
        meta_dict = getattr(module, "PLUGIN_META", {})
        meta = PluginMetadata(
            name=meta_dict.get("name", name),
            version=meta_dict.get("version", "0.0.1"),
            author=meta_dict.get("author", "unknown"),
            description=meta_dict.get("description", ""),
        )

        # Call register function
        register_fn = getattr(module, "register", None)
        if register_fn and callable(register_fn):
            register_fn(registry)
            self._loaded.append(meta)
            logger.info(f"Loaded plugin: {meta}")
        else:
            logger.warning(f"Plugin '{name}' has no register() function")

    def list_loaded(self) -> list[PluginMetadata]:
        """List all loaded plugins."""
        return list(self._loaded)
