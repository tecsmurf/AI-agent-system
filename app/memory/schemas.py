"""
MemoryDocument — Structured schemas for persistent memory artifacts.

Every interaction becomes a MemoryDocument with rich metadata,
importance scoring, tags, and embedding references.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


class MemoryMetadata(BaseModel):
    """Structured metadata attached to every memory document."""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    session_id: str = ""
    topic: str = ""
    tags: list[str] = Field(default_factory=list)
    importance_score: float = 0.5
    persona: str = "default"
    reasoning_policy: str = "balanced"
    model_used: str = ""
    retrieval_confidence: float = 0.0
    memory_type: str = "episodic"  # short-term, long-term, episodic, semantic
    access_count: int = 0
    last_accessed: Optional[datetime] = None


class MemoryDocument(BaseModel):
    """
    A structured memory artifact.

    Represents a single knowledge unit — an interaction, insight,
    or learned concept stored persistently.
    """
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:12])
    title: str = ""
    query: str = ""
    reasoning: list[str] = Field(default_factory=list)
    response: str = ""
    insights: list[str] = Field(default_factory=list)
    tool_used: str = ""
    confidence: float = 0.0
    metadata: MemoryMetadata = Field(default_factory=MemoryMetadata)
    embedding_ref: Optional[str] = None  # reference to stored embedding
    related_ids: list[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        """Render this memory as a structured markdown document."""
        lines = [f"# {self.title or self.query[:60]}"]
        lines.append("")
        lines.append(f"Date: {self.metadata.timestamp.strftime('%Y-%m-%d %H:%M')}")
        lines.append(f"Session ID: {self.metadata.session_id}")
        lines.append(f"Memory ID: {self.id}")
        lines.append(f"Persona: {self.metadata.persona}")
        lines.append(f"Policy: {self.metadata.reasoning_policy}")
        lines.append(f"Model: {self.metadata.model_used}")
        lines.append("")
        lines.append("---")
        lines.append("")

        lines.append("## User Query")
        lines.append(self.query)
        lines.append("")

        if self.reasoning:
            lines.append("## Agent Reasoning")
            for step in self.reasoning:
                lines.append(f"- {step}")
            lines.append("")

        lines.append("## Response")
        lines.append(self.response[:2000])
        lines.append("")

        if self.insights:
            lines.append("## Key Insights")
            for insight in self.insights:
                lines.append(f"- {insight}")
            lines.append("")

        lines.append("---")
        lines.append("")
        lines.append(f"**Tags:** {', '.join(self.metadata.tags)}")
        lines.append(f"**Importance:** {self.metadata.importance_score:.2f}")
        lines.append(f"**Tool Used:** {self.tool_used}")
        lines.append(f"**Confidence:** {self.confidence:.2f}")
        lines.append(f"**Type:** {self.metadata.memory_type}")

        if self.embedding_ref:
            lines.append(f"**Embedding:** {self.embedding_ref}")

        return "\n".join(lines)

    def get_searchable_text(self) -> str:
        """Get combined text for embedding generation."""
        parts = [self.title, self.query, self.response[:500]]
        parts.extend(self.insights)
        parts.extend(self.metadata.tags)
        return " ".join(p for p in parts if p)
