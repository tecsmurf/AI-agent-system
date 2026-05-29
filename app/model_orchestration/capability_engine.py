"""
CapabilityEngine — Analyzes and scores model capabilities.

Takes discovered models and produces a detailed capability profile
for each one, enabling intelligent routing decisions.

Scoring dimensions:
  - reasoning: complex multi-step logic
  - coding: code generation, debugging, review
  - speed: inference speed rating
  - creativity: creative writing, brainstorming
  - analysis: data analysis, comparison
  - instruction_following: prompt adherence
  - context_efficiency: effective use of large context
"""

from __future__ import annotations

import logging
from typing import Optional

from pydantic import BaseModel, Field

from app.model_orchestration.discovery import DiscoveredModel

logger = logging.getLogger("agent.orchestration.capability")


class ModelCapabilityProfile(BaseModel):
    """Detailed capability scores for a model."""
    model_key: str               # provider/name
    model_name: str
    provider: str
    runtime: str                 # local or cloud

    # Scores 0.0 - 1.0
    reasoning: float = 0.5
    coding: float = 0.5
    speed: float = 0.5
    creativity: float = 0.5
    analysis: float = 0.5
    instruction_following: float = 0.5
    context_efficiency: float = 0.5

    # Metadata
    context_length: int = 4096
    parameter_count: str = ""
    size_gb: float = 0.0
    family: str = ""
    tags: list[str] = Field(default_factory=list)

    # Computed
    overall_score: float = 0.5

    @property
    def best_capability(self) -> str:
        """Return the highest-scoring capability."""
        scores = {
            "reasoning": self.reasoning,
            "coding": self.coding,
            "speed": self.speed,
            "creativity": self.creativity,
            "analysis": self.analysis,
            "instruction_following": self.instruction_following,
        }
        return max(scores, key=scores.get)

    def get_score_for(self, capability: str) -> float:
        """Get score for a specific capability."""
        return getattr(self, capability, 0.5)


# ─── Known Model Profiles ──────────────────────────────────

# Pre-defined capability profiles for known model families.
# These serve as defaults that can be refined by benchmarking.
KNOWN_PROFILES: dict[str, dict[str, float]] = {
    # Qwen family
    "qwen": {
        "reasoning": 0.82, "coding": 0.80, "speed": 0.60,
        "creativity": 0.70, "analysis": 0.80, "instruction_following": 0.85,
    },
    "qwen-coder": {
        "reasoning": 0.72, "coding": 0.95, "speed": 0.60,
        "creativity": 0.50, "analysis": 0.65, "instruction_following": 0.80,
    },
    # Llama family
    "llama": {
        "reasoning": 0.75, "coding": 0.70, "speed": 0.70,
        "creativity": 0.72, "analysis": 0.73, "instruction_following": 0.78,
    },
    "codellama": {
        "reasoning": 0.60, "coding": 0.90, "speed": 0.65,
        "creativity": 0.40, "analysis": 0.55, "instruction_following": 0.70,
    },
    # Mistral family
    "mistral": {
        "reasoning": 0.70, "coding": 0.68, "speed": 0.85,
        "creativity": 0.72, "analysis": 0.70, "instruction_following": 0.75,
    },
    "mixtral": {
        "reasoning": 0.80, "coding": 0.75, "speed": 0.55,
        "creativity": 0.72, "analysis": 0.78, "instruction_following": 0.78,
    },
    # DeepSeek family
    "deepseek": {
        "reasoning": 0.92, "coding": 0.88, "speed": 0.45,
        "creativity": 0.65, "analysis": 0.90, "instruction_following": 0.82,
    },
    # Gemma family
    "gemma": {
        "reasoning": 0.65, "coding": 0.62, "speed": 0.90,
        "creativity": 0.60, "analysis": 0.62, "instruction_following": 0.70,
    },
    # Phi family
    "phi": {
        "reasoning": 0.72, "coding": 0.75, "speed": 0.88,
        "creativity": 0.60, "analysis": 0.70, "instruction_following": 0.75,
    },
    # Cloud: OpenAI
    "gpt-4o": {
        "reasoning": 0.95, "coding": 0.92, "speed": 0.75,
        "creativity": 0.90, "analysis": 0.93, "instruction_following": 0.95,
    },
    "gpt-4o-mini": {
        "reasoning": 0.78, "coding": 0.75, "speed": 0.92,
        "creativity": 0.75, "analysis": 0.76, "instruction_following": 0.85,
    },
    # Cloud: Anthropic
    "claude": {
        "reasoning": 0.96, "coding": 0.93, "speed": 0.65,
        "creativity": 0.92, "analysis": 0.95, "instruction_following": 0.97,
    },
    "claude-haiku": {
        "reasoning": 0.75, "coding": 0.72, "speed": 0.95,
        "creativity": 0.70, "analysis": 0.72, "instruction_following": 0.82,
    },
    # Cloud: Google
    "gemini": {
        "reasoning": 0.92, "coding": 0.88, "speed": 0.70,
        "creativity": 0.85, "analysis": 0.90, "instruction_following": 0.90,
    },
}


def _match_known_profile(model: DiscoveredModel) -> Optional[dict[str, float]]:
    """Match a model to a known capability profile."""
    name = model.name.lower()
    family = model.family.lower()

    # Direct name matches first
    for pattern, profile in KNOWN_PROFILES.items():
        if pattern in name:
            return profile

    # Family-level fallback
    if family in KNOWN_PROFILES:
        return KNOWN_PROFILES[family]

    # Check tags
    if "coding" in model.tags:
        # Coding-focused model
        return {
            "reasoning": 0.65, "coding": 0.85, "speed": 0.60,
            "creativity": 0.45, "analysis": 0.60, "instruction_following": 0.72,
        }

    return None


class CapabilityEngine:
    """
    Analyzes model capabilities and produces scored profiles.

    Features:
      - Known profile matching for recognized models
      - Heuristic scoring for unknown models (based on size, family, tags)
      - Overall score computation with configurable weights
      - Best-model-for-task queries
    """

    def __init__(self):
        self._profiles: dict[str, ModelCapabilityProfile] = {}
        self._weights = {
            "reasoning": 0.25,
            "coding": 0.20,
            "speed": 0.15,
            "creativity": 0.10,
            "analysis": 0.15,
            "instruction_following": 0.15,
        }

    def analyze(self, model: DiscoveredModel) -> ModelCapabilityProfile:
        """Analyze a discovered model and produce its capability profile."""
        known = _match_known_profile(model)

        if known:
            scores = known
        else:
            scores = self._heuristic_scores(model)

        # Speed adjustments based on runtime
        speed = scores.get("speed", 0.5)
        if model.runtime == "local":
            # Large local models are slower
            if model.size_gb > 20:
                speed = max(0.2, speed - 0.25)
            elif model.size_gb > 10:
                speed = max(0.3, speed - 0.15)
        elif model.runtime == "cloud":
            speed = min(0.95, speed + 0.10)  # Cloud generally faster

        # Context efficiency
        ctx_eff = 0.5
        if model.context_length >= 128000:
            ctx_eff = 0.95
        elif model.context_length >= 32768:
            ctx_eff = 0.80
        elif model.context_length >= 8192:
            ctx_eff = 0.65

        profile = ModelCapabilityProfile(
            model_key=model.key,
            model_name=model.name,
            provider=model.provider,
            runtime=model.runtime,
            reasoning=scores.get("reasoning", 0.5),
            coding=scores.get("coding", 0.5),
            speed=round(speed, 2),
            creativity=scores.get("creativity", 0.5),
            analysis=scores.get("analysis", 0.5),
            instruction_following=scores.get("instruction_following", 0.5),
            context_efficiency=ctx_eff,
            context_length=model.context_length,
            parameter_count=model.parameter_count,
            size_gb=model.size_gb,
            family=model.family,
            tags=model.tags,
        )

        # Compute overall score
        profile.overall_score = round(sum(
            profile.get_score_for(cap) * weight
            for cap, weight in self._weights.items()
        ), 3)

        self._profiles[model.key] = profile
        logger.debug(
            f"Analyzed {model.key}: overall={profile.overall_score:.2f}, "
            f"best={profile.best_capability}"
        )
        return profile

    def analyze_all(self, models: list[DiscoveredModel]) -> list[ModelCapabilityProfile]:
        """Analyze all discovered models."""
        return [self.analyze(m) for m in models]

    def get_profile(self, key: str) -> Optional[ModelCapabilityProfile]:
        """Get a specific model's profile."""
        return self._profiles.get(key)

    def get_all_profiles(self) -> list[ModelCapabilityProfile]:
        """Get all analyzed profiles."""
        return list(self._profiles.values())

    def best_for_capability(self, capability: str, runtime: str = "") -> Optional[ModelCapabilityProfile]:
        """Find the best model for a specific capability."""
        candidates = list(self._profiles.values())
        if runtime:
            candidates = [p for p in candidates if p.runtime == runtime]
        if not candidates:
            return None
        return max(candidates, key=lambda p: p.get_score_for(capability))

    def ranked_for_capability(self, capability: str, limit: int = 5) -> list[ModelCapabilityProfile]:
        """Get models ranked by a specific capability."""
        profiles = list(self._profiles.values())
        profiles.sort(key=lambda p: p.get_score_for(capability), reverse=True)
        return profiles[:limit]

    def _heuristic_scores(self, model: DiscoveredModel) -> dict[str, float]:
        """Generate heuristic capability scores for unknown models."""
        # Base scores scaled by model size
        if model.size_gb > 20:
            base = 0.75
        elif model.size_gb > 10:
            base = 0.65
        elif model.size_gb > 5:
            base = 0.55
        elif model.size_gb > 1:
            base = 0.45
        else:
            base = 0.50  # Unknown size, moderate default

        return {
            "reasoning": base,
            "coding": base - 0.05,
            "speed": max(0.3, 1.0 - base),
            "creativity": base - 0.05,
            "analysis": base,
            "instruction_following": base,
        }

    def get_summary(self) -> dict:
        """Get summary stats of all analyzed models."""
        profiles = list(self._profiles.values())
        if not profiles:
            return {"total_models": 0}
        return {
            "total_models": len(profiles),
            "local_models": sum(1 for p in profiles if p.runtime == "local"),
            "cloud_models": sum(1 for p in profiles if p.runtime == "cloud"),
            "best_overall": max(profiles, key=lambda p: p.overall_score).model_key,
            "best_reasoning": max(profiles, key=lambda p: p.reasoning).model_key,
            "best_coding": max(profiles, key=lambda p: p.coding).model_key,
            "best_speed": max(profiles, key=lambda p: p.speed).model_key,
        }
