"""
AgentMessage & AgentTask — Inter-agent communication protocols.

Defines the message format for agents to communicate, delegate tasks,
and report results through the EventBus.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional, Any

from pydantic import BaseModel, Field


class AgentMessage(BaseModel):
    """A message passed between agents."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    sender: str = ""
    receiver: str = ""
    content: str = ""
    msg_type: str = "request"  # request, response, delegate, broadcast
    priority: int = 1  # 1=normal, 2=high, 3=critical
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)
    parent_id: Optional[str] = None  # for threading replies


class AgentTask(BaseModel):
    """A task that can be assigned to a specialized agent."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    query: str = ""
    task_type: str = "general"  # research, code, analyze, critique, general
    assigned_to: str = ""
    assigned_by: str = "coordinator"
    context: str = ""
    constraints: list[str] = Field(default_factory=list)
    status: str = "pending"  # pending, running, completed, failed
    result: str = ""
    confidence: float = 0.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0.0


class AgentCapability(BaseModel):
    """Describes what a specialized agent can do."""
    name: str
    role: str
    description: str
    specialties: list[str] = Field(default_factory=list)
    preferred_tools: list[str] = Field(default_factory=list)
    confidence_threshold: float = 0.7
    max_steps: int = 3
