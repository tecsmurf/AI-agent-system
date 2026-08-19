"""
Memory commands — recall, memory, knowledge, remember.

Voice commands for interacting with the semantic memory system:
remembering information, recalling past knowledge, and viewing
memory statistics.
"""

from __future__ import annotations

import logging

from app.voice.router import CommandCategory, CommandDefinition

logger = logging.getLogger("agent.voice.commands.memory")


def _cmd_recall(match, context: dict) -> str:
    """Search across past memories."""
    query = match.group(1).strip()
    return f"__RECALL__:{query}"


def _cmd_remember(match, context: dict) -> str:
    """Store information in memory."""
    info = match.group(1).strip()
    return f"__REMEMBER__:{info}"


def _cmd_memory_stats(match, context: dict) -> str:
    """Show memory statistics."""
    return "__MEMORY_STATS__"


def _cmd_knowledge_graph(match, context: dict) -> str:
    """Show knowledge graph stats."""
    return "__KNOWLEDGE_GRAPH__"


def _cmd_forget(match, context: dict) -> str:
    """Remove a memory (with confirmation)."""
    query = match.group(1).strip()
    return f"__FORGET__:{query}"


def _cmd_memory_search(match, context: dict) -> str:
    """Semantic search in memory."""
    query = match.group(1).strip()
    return f"__MEMORY_SEARCH__:{query}"


def _cmd_memory_clear(match, context: dict) -> str:
    """Clear all memories (with confirmation)."""
    return "__MEMORY_CLEAR__"


def _cmd_memory_export(match, context: dict) -> str:
    """Export memories to file."""
    return "__MEMORY_EXPORT__"


# ── Command definitions ──────────────────────────────────────────

MEMORY_COMMANDS = [
    CommandDefinition(
        name="recall",
        category=CommandCategory.MEMORY,
        patterns=[
            r"^recall\s+(.+)",
            r"^do you remember\s+(.+)",
            r"^what do you know about\s+(.+)",
        ],
        handler=_cmd_recall,
        description="Search past memories",
        examples=["recall our conversation about Python", "do you remember the bug fix"],
        priority=5,
    ),
    CommandDefinition(
        name="remember",
        category=CommandCategory.MEMORY,
        patterns=[
            r"^remember\s+(.+)",
            r"^store (?:this|that)?\s*:?\s*(.+)",
            r"^save (?:this|that)?\s*:?\s*(.+)",
            r"^note\s+(.+)",
        ],
        handler=_cmd_remember,
        description="Store information in memory",
        examples=["remember my API key is xyz", "note meeting at 3pm"],
        priority=5,
    ),
    CommandDefinition(
        name="memory_stats",
        category=CommandCategory.MEMORY,
        patterns=[
            r"^memory$",
            r"^memory stats$",
            r"^show memory$",
            r"^how much do you remember",
        ],
        handler=_cmd_memory_stats,
        description="Show memory statistics",
        examples=["memory", "memory stats"],
        priority=5,
    ),
    CommandDefinition(
        name="knowledge_graph",
        category=CommandCategory.MEMORY,
        patterns=[
            r"^knowledge$",
            r"^knowledge graph$",
            r"^graph-k$",
        ],
        handler=_cmd_knowledge_graph,
        description="Show knowledge graph stats",
        examples=["knowledge", "knowledge graph"],
        priority=5,
    ),
    CommandDefinition(
        name="forget",
        category=CommandCategory.MEMORY,
        patterns=[
            r"^forget\s+(.+)",
            r"^delete memory\s+(.+)",
        ],
        handler=_cmd_forget,
        description="Remove a memory",
        examples=["forget the API key"],
        priority=5,
        requires_confirmation=True,
        risk_level="medium",
    ),
    CommandDefinition(
        name="memory_search",
        category=CommandCategory.MEMORY,
        patterns=[
            r"^search memory\s+(.+)",
            r"^find in memory\s+(.+)",
        ],
        handler=_cmd_memory_search,
        description="Semantic search in memory",
        examples=["search memory Python bugs"],
        priority=5,
    ),
    CommandDefinition(
        name="memory_clear",
        category=CommandCategory.MEMORY,
        patterns=[
            r"^clear (?:all )?memor(?:y|ies)$",
            r"^erase (?:all )?memor(?:y|ies)$",
        ],
        handler=_cmd_memory_clear,
        description="Clear all memories",
        examples=["clear memory"],
        priority=5,
        requires_confirmation=True,
        risk_level="critical",
    ),
    CommandDefinition(
        name="memory_export",
        category=CommandCategory.MEMORY,
        patterns=[
            r"^export memor(?:y|ies)$",
            r"^save memor(?:y|ies) to file$",
        ],
        handler=_cmd_memory_export,
        description="Export memories to file",
        examples=["export memory"],
        priority=5,
    ),
]
