"""
PromptManager — Versioned prompt template system.

Loads prompt templates from files, supports variable substitution,
and enables prompt versioning for reproducibility and experimentation.
"""

from __future__ import annotations

import os
import logging
from typing import Optional

logger = logging.getLogger("agent.prompts")

PROMPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "prompts",
)


class PromptManager:
    """
    Manages versioned prompt templates.

    Templates are stored as .txt files in the prompts/ directory.
    Supports variable substitution via {variable_name} placeholders.
    """

    def __init__(self, prompts_dir: str = PROMPTS_DIR):
        self.prompts_dir = prompts_dir
        self._cache: dict[str, str] = {}
        os.makedirs(prompts_dir, exist_ok=True)

    def load(self, name: str, version: int = 1) -> str:
        """
        Load a prompt template by name and version.

        Args:
            name: Prompt name (e.g., "tool_selection")
            version: Version number (default 1)

        Returns:
            The raw template string with {placeholders}
        """
        key = f"{name}_v{version}"
        if key in self._cache:
            return self._cache[key]

        filepath = os.path.join(self.prompts_dir, f"{key}.txt")
        if not os.path.exists(filepath):
            logger.warning(f"Prompt template not found: {filepath}")
            return ""

        with open(filepath, "r", encoding="utf-8") as f:
            template = f.read()

        self._cache[key] = template
        logger.debug(f"Loaded prompt: {key} ({len(template)} chars)")
        return template

    def render(self, name: str, version: int = 1, **kwargs) -> str:
        """
        Load and render a prompt template with variable substitution.

        Args:
            name: Prompt name
            version: Version number
            **kwargs: Variables to substitute in the template

        Returns:
            The rendered prompt string
        """
        template = self.load(name, version)
        if not template:
            return ""

        try:
            rendered = template.format(**kwargs)
            return rendered
        except KeyError as e:
            logger.error(f"Missing template variable: {e}")
            return template

    def list_prompts(self) -> list[dict]:
        """List all available prompt templates."""
        prompts = []
        if not os.path.exists(self.prompts_dir):
            return prompts

        for filename in sorted(os.listdir(self.prompts_dir)):
            if filename.endswith(".txt"):
                name = filename[:-4]
                filepath = os.path.join(self.prompts_dir, filename)
                size = os.path.getsize(filepath)
                prompts.append({"name": name, "file": filename, "size_bytes": size})

        return prompts

    def save(self, name: str, version: int, content: str) -> None:
        """Save a new prompt template version."""
        key = f"{name}_v{version}"
        filepath = os.path.join(self.prompts_dir, f"{key}.txt")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        self._cache[key] = content
        logger.info(f"Saved prompt: {key}")
