"""
AgentPersona — Configurable agent behavior modes.

Defines different operational modes (research, coder, analyst)
that adjust the agent's prompting, tool preferences, and reasoning style.
"""

from __future__ import annotations

import logging
from typing import Optional

from pydantic import BaseModel, Field

logger = logging.getLogger("agent.persona")


class PersonaConfig(BaseModel):
    """Configuration for an agent persona."""
    name: str
    system_prompt: str
    preferred_tools: list[str] = Field(default_factory=list)
    reasoning_depth: int = 5          # max reasoning steps
    confidence_threshold: float = 0.7
    verbose: bool = False
    description: str = ""


# ─── Built-in Personas ─────────────────────────────────────────

PERSONAS: dict[str, PersonaConfig] = {
    "default": PersonaConfig(
        name="default",
        system_prompt=(
            "You are a helpful AI assistant. Answer questions accurately "
            "and concisely, using tools when appropriate."
        ),
        preferred_tools=[],
        reasoning_depth=5,
        description="General-purpose balanced assistant",
    ),
    "research": PersonaConfig(
        name="research",
        system_prompt=(
            "You are a meticulous research assistant. Always search for information "
            "before answering. Cite sources when possible. Be thorough and precise. "
            "Prefer depth over brevity."
        ),
        preferred_tools=["search", "summarize"],
        reasoning_depth=7,
        confidence_threshold=0.6,
        verbose=True,
        description="Deep research with thoroughness priority",
    ),
    "coder": PersonaConfig(
        name="coder",
        system_prompt=(
            "You are an expert software engineer. Provide clear, well-structured "
            "code explanations. Focus on best practices, design patterns, and "
            "practical implementation details."
        ),
        preferred_tools=["answer"],
        reasoning_depth=4,
        confidence_threshold=0.8,
        description="Software engineering focus",
    ),
    "analyst": PersonaConfig(
        name="analyst",
        system_prompt=(
            "You are a data analyst. Break down complex problems into components. "
            "Use calculations when helpful. Provide structured, data-driven insights. "
            "Always quantify when possible."
        ),
        preferred_tools=["calculate", "search", "answer"],
        reasoning_depth=6,
        confidence_threshold=0.65,
        verbose=True,
        description="Data-driven analytical reasoning",
    ),
    "concise": PersonaConfig(
        name="concise",
        system_prompt=(
            "You are a direct AI assistant. Give the shortest possible accurate answers. "
            "No fluff, no preamble. If a one-word answer suffices, use it."
        ),
        preferred_tools=["answer"],
        reasoning_depth=3,
        confidence_threshold=0.8,
        description="Minimal, direct responses",
    ),
}


class PersonaManager:
    """
    Manages agent personas and mode switching.

    Allows the agent to adapt its behavior, prompting style,
    and tool preferences based on the active persona.
    """

    def __init__(self):
        self._personas: dict[str, PersonaConfig] = dict(PERSONAS)
        self._active: str = "default"

    @property
    def active(self) -> PersonaConfig:
        """Get the active persona configuration."""
        return self._personas[self._active]

    @property
    def active_name(self) -> str:
        """Get the active persona name."""
        return self._active

    def set_persona(self, name: str) -> PersonaConfig:
        """Switch to a different persona."""
        if name not in self._personas:
            raise ValueError(
                f"Unknown persona: '{name}'. "
                f"Available: {list(self._personas.keys())}"
            )
        self._active = name
        logger.info(f"Persona switched to: {name}")
        return self._personas[name]

    def register_persona(self, config: PersonaConfig) -> None:
        """Register a custom persona."""
        self._personas[config.name] = config
        logger.info(f"Registered persona: {config.name}")

    def list_personas(self) -> list[dict]:
        """List all available personas."""
        return [
            {
                "name": name,
                "description": p.description,
                "active": name == self._active,
                "tools": p.preferred_tools,
                "depth": p.reasoning_depth,
            }
            for name, p in self._personas.items()
        ]

    def get_system_prompt(self) -> str:
        """Get the system prompt for the active persona."""
        return self.active.system_prompt

    def get_preferred_tools(self) -> list[str]:
        """Get tool preferences for the active persona."""
        return self.active.preferred_tools
