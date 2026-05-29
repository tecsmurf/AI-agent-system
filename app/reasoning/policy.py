"""
ReasoningPolicy — Configurable reasoning engine policies.

Controls how the agent reasons: max steps, confidence thresholds,
stop conditions, and adaptive behavior.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel

logger = logging.getLogger("agent.reasoning.policy")


class ReasoningPolicy(BaseModel):
    """
    Configurable policy that controls the agent's reasoning behavior.

    Adjust these parameters to trade off between thoroughness
    and speed, or to match different task types.
    """
    # Step control
    max_steps: int = 5
    max_retries: int = 2

    # Confidence thresholds
    stop_on_confidence: float = 0.9   # Stop immediately if confidence exceeds this
    min_confidence: float = 0.3       # Below this, ask for clarification
    execute_threshold: float = 0.7    # Above this, execute without full reflection

    # Behavior flags
    enable_reflection: bool = True
    enable_planning: bool = True
    enable_memory_recall: bool = True
    enable_streaming: bool = True

    # Depth control
    reflection_depth: str = "auto"    # "none", "quick", "full", "auto"
    planning_threshold: int = 2       # min complexity indicators to trigger planning


# ─── Preset Policies ───────────────────────────────────────────

POLICIES: dict[str, ReasoningPolicy] = {
    "balanced": ReasoningPolicy(
        max_steps=5,
        max_retries=2,
        stop_on_confidence=0.9,
        reflection_depth="auto",
    ),
    "thorough": ReasoningPolicy(
        max_steps=8,
        max_retries=3,
        stop_on_confidence=0.95,
        min_confidence=0.2,
        execute_threshold=0.6,
        enable_reflection=True,
        reflection_depth="full",
        planning_threshold=1,
    ),
    "fast": ReasoningPolicy(
        max_steps=3,
        max_retries=1,
        stop_on_confidence=0.7,
        min_confidence=0.4,
        execute_threshold=0.8,
        enable_reflection=False,
        enable_planning=False,
        reflection_depth="none",
    ),
    "cautious": ReasoningPolicy(
        max_steps=6,
        max_retries=3,
        stop_on_confidence=0.95,
        min_confidence=0.4,
        execute_threshold=0.6,
        enable_reflection=True,
        reflection_depth="full",
    ),
}


def get_policy(name: str = "balanced") -> ReasoningPolicy:
    """Get a named reasoning policy."""
    if name not in POLICIES:
        logger.warning(f"Unknown policy '{name}', using 'balanced'")
        return POLICIES["balanced"]
    return POLICIES[name]
