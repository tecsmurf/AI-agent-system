"""
Agent commands — ask, delegate, team, personas, models.

Voice commands that interact with the AI agent for reasoning,
delegation, persona switching, and model management.
"""

from __future__ import annotations

import logging

from app.voice.router import CommandCategory, CommandDefinition

logger = logging.getLogger("agent.voice.commands.agent")


def _cmd_ask(match, context: dict) -> str:
    """Ask the agent a question (default fallback)."""
    query = match.group(1).strip() if match.lastindex else ""
    if not query:
        return "What would you like to ask?"
    # This would be routed to agent.run() by the commander
    return f"__AGENT_QUERY__:{query}"


def _cmd_delegate(match, context: dict) -> str:
    """Delegate to the best specialist agent."""
    query = match.group(1).strip()
    return f"__DELEGATE__:{query}"


def _cmd_team(match, context: dict) -> str:
    """Run multiple agents and merge results."""
    query = match.group(1).strip()
    return f"__TEAM__:{query}"


def _cmd_list_agents(match, context: dict) -> str:
    """List available specialist agents."""
    try:
        from app.agents.coordinator import AgentCoordinator
        coord = AgentCoordinator.__new__(AgentCoordinator)
        if hasattr(coord, "get_agents_info"):
            info = coord.get_agents_info()
            if info:
                lines = ["Available Agents:"]
                for a in info:
                    name = a.get("name", "Unknown")
                    desc = a.get("description", "")
                    lines.append(f"  • {name}: {desc}")
                return "\n".join(lines)
        return "Agent list unavailable."
    except Exception:
        return "Available agents: Researcher, Coder, Critic, Analyst"


def _cmd_persona(match, context: dict) -> str:
    """Switch agent persona."""
    persona_name = match.group(1).strip()
    return f"__PERSONA__:{persona_name}"


def _cmd_list_personas(match, context: dict) -> str:
    """List available personas."""
    try:
        from app.core.personas import PersonaManager
        manager = PersonaManager()
        personas = manager.list_personas()
        if personas:
            lines = ["Available Personas:"]
            for p in personas:
                name = p.get("name", "Unknown")
                lines.append(f"  • {name}")
            return "\n".join(lines)
    except Exception:
        pass
    return "Default personas: default, expert, creative, concise"


def _cmd_model(match, context: dict) -> str:
    """Switch the active model."""
    model_spec = match.group(1).strip()
    return f"__MODEL__:{model_spec}"


def _cmd_list_models(match, context: dict) -> str:
    """List available models."""
    return "__LIST_MODELS__"


def _cmd_think(match, context: dict) -> str:
    """Ask agent to think step by step."""
    query = match.group(1).strip() if match.lastindex else ""
    return f"__AGENT_QUERY__:Think step by step: {query}"


# ── Command definitions ──────────────────────────────────────────

AGENT_COMMANDS = [
    CommandDefinition(
        name="ask",
        category=CommandCategory.AGENT,
        patterns=[
            r"^ask\s+(.+)",
            r"^(?:can you |please )?(?:tell me|explain)\s+(.+)",
        ],
        handler=_cmd_ask,
        description="Ask the agent a question",
        examples=["ask what is Python", "tell me about AI"],
        priority=3,  # Low priority so specific commands match first
    ),
    CommandDefinition(
        name="delegate",
        category=CommandCategory.AGENT,
        patterns=[
            r"^delegate\s+(.+)",
            r"^send to (?:an? )?agent\s+(.+)",
        ],
        handler=_cmd_delegate,
        description="Delegate to specialist agent",
        examples=["delegate analyze this code"],
        priority=5,
    ),
    CommandDefinition(
        name="team",
        category=CommandCategory.AGENT,
        patterns=[
            r"^team\s+(.+)",
            r"^(?:multi|multiple) agents?\s+(.+)",
        ],
        handler=_cmd_team,
        description="Run multiple agents on a task",
        examples=["team research quantum computing"],
        priority=5,
    ),
    CommandDefinition(
        name="list_agents",
        category=CommandCategory.AGENT,
        patterns=[
            r"^agents$",
            r"^list agents$",
            r"^show agents$",
        ],
        handler=_cmd_list_agents,
        description="List specialist agents",
        examples=["agents", "list agents"],
        priority=5,
    ),
    CommandDefinition(
        name="persona",
        category=CommandCategory.AGENT,
        patterns=[
            r"^persona\s+(.+)",
            r"^switch persona\s+(.+)",
            r"^be\s+(\w+)$",
        ],
        handler=_cmd_persona,
        description="Switch agent persona",
        examples=["persona expert", "be creative"],
        priority=5,
    ),
    CommandDefinition(
        name="list_personas",
        category=CommandCategory.AGENT,
        patterns=[
            r"^personas$",
            r"^list personas$",
        ],
        handler=_cmd_list_personas,
        description="List available personas",
        examples=["personas"],
        priority=5,
    ),
    CommandDefinition(
        name="model",
        category=CommandCategory.AGENT,
        patterns=[
            r"^model\s+(.+)",
            r"^switch model\s+(.+)",
            r"^use model\s+(.+)",
        ],
        handler=_cmd_model,
        description="Switch the active model",
        examples=["model llama3", "use model gpt-4"],
        priority=5,
    ),
    CommandDefinition(
        name="list_models",
        category=CommandCategory.AGENT,
        patterns=[
            r"^models$",
            r"^list models$",
            r"^show models$",
        ],
        handler=_cmd_list_models,
        description="List available models",
        examples=["models"],
        priority=5,
    ),
    CommandDefinition(
        name="think",
        category=CommandCategory.AGENT,
        patterns=[
            r"^think (?:about|through)\s+(.+)",
            r"^reason (?:about|through)\s+(.+)",
        ],
        handler=_cmd_think,
        description="Think step by step about a topic",
        examples=["think about this problem", "reason through the design"],
        priority=5,
    ),
]
