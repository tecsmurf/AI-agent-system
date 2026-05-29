"""
Models package — re-exports all data models for backward compatibility.

The Pydantic data models (ToolMetadata, MemoryEntry, etc.) live in
app/models.py but this __init__.py re-exports them so existing
imports like `from app.models import ToolMetadata` continue to work
even though app/models/ is now a package containing provider models.
"""

# Re-export everything from the data models module
# The actual models are in _data_models.py (renamed from models.py)
from app.models._data_models import (
    ToolMetadata,
    ToolResult,
    ToolDecision,
    AgentStep,
    MemoryEntry,
    ReflectionResult,
    SubTask,
    ExecutionPlan,
    ValidationResult,
)

__all__ = [
    "ToolMetadata",
    "ToolResult",
    "ToolDecision",
    "AgentStep",
    "MemoryEntry",
    "ReflectionResult",
    "SubTask",
    "ExecutionPlan",
    "ValidationResult",
]
