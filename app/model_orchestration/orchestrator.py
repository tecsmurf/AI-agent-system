"""
ModelOrchestrator — Intelligent dynamic model routing engine.

The central orchestration layer that:
  1. Discovers available models (local + cloud)
  2. Analyzes capabilities per model
  3. Detects hardware constraints
  4. Assigns optimal models to agents/tasks dynamically
  5. Manages fallback chains for resilience
  6. Supports manual override

This transforms the runtime from static model selection
into adaptive multi-model orchestration infrastructure.
"""

from __future__ import annotations

import time
import logging
from typing import Optional

from app.model_orchestration.discovery import discover_all, DiscoveredModel, DiscoveryResult
from app.model_orchestration.capability_engine import CapabilityEngine, ModelCapabilityProfile
from app.model_orchestration.hardware_analyzer import HardwareAnalyzer, HardwareProfile
from app.model_orchestration.fallback_router import FallbackRouter
from app.models.base import ModelConfig
from app.provider import get_model_manager, _create_provider

logger = logging.getLogger("agent.orchestration.orchestrator")

# ─── Agent → Capability Mapping ─────────────────────────────

AGENT_REQUIREMENTS = {
    "researcher": {
        "primary": "reasoning",
        "secondary": "analysis",
        "min_context": 8192,
        "prefer_runtime": "",  # no preference
    },
    "coder": {
        "primary": "coding",
        "secondary": "instruction_following",
        "min_context": 8192,
        "prefer_runtime": "",
    },
    "critic": {
        "primary": "reasoning",
        "secondary": "analysis",
        "min_context": 8192,
        "prefer_runtime": "",
    },
    "analyst": {
        "primary": "analysis",
        "secondary": "reasoning",
        "min_context": 4096,
        "prefer_runtime": "",
    },
    "default": {
        "primary": "reasoning",
        "secondary": "instruction_following",
        "min_context": 4096,
        "prefer_runtime": "",
    },
    "fast": {
        "primary": "speed",
        "secondary": "instruction_following",
        "min_context": 4096,
        "prefer_runtime": "local",
    },
}


class ModelAssignment(dict):
    """Agent-to-model assignment map with metadata."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._reasons: dict[str, str] = {}

    def set(self, agent: str, model_key: str, reason: str = "") -> None:
        self[agent] = model_key
        self._reasons[agent] = reason

    def get_reason(self, agent: str) -> str:
        return self._reasons.get(agent, "")


class ModelOrchestrator:
    """
    Intelligent model orchestration engine.

    Lifecycle:
      1. scan() — discover models
      2. analyze() — score capabilities
      3. assign() — map agents to optimal models
      4. get_model_for() — runtime model lookup
      5. Fallback routing handles failures automatically

    Supports:
      - Auto mode: fully automatic assignment
      - Manual override: force specific model for any agent
      - Hybrid: auto for some agents, manual for others
    """

    def __init__(self):
        self.capability_engine = CapabilityEngine()
        self.hardware = HardwareAnalyzer()
        self.fallback = FallbackRouter()

        self._discovery: Optional[DiscoveryResult] = None
        self._hw_profile: Optional[HardwareProfile] = None
        self._assignments = ModelAssignment()
        self._overrides: dict[str, str] = {}  # manual overrides
        self._initialized = False

    # ─── Initialization ─────────────────────────────────────

    def initialize(self) -> dict:
        """
        Full initialization: discover → analyze → assign.

        Returns a summary of what was found and assigned.
        """
        start = time.time()

        # 1. Hardware detection
        self._hw_profile = self.hardware.analyze()

        # 2. Model discovery
        self._discovery = discover_all()

        # 3. Capability analysis
        profiles = self.capability_engine.analyze_all(self._discovery.models)

        # 4. Build fallback chains
        self._build_fallback_chains(profiles)

        # 5. Auto-assign models to agents
        self._auto_assign(profiles)

        # 6. Register discovered models with ModelManager
        self._register_models()

        self._initialized = True
        duration = (time.time() - start) * 1000

        summary = {
            "models_discovered": len(self._discovery.models),
            "local_models": self._discovery.local_count,
            "cloud_models": self._discovery.cloud_count,
            "hardware": {
                "gpu": self._hw_profile.gpu_name if self._hw_profile.gpu_available else "None",
                "vram_gb": self._hw_profile.gpu_vram_gb,
                "ram_gb": self._hw_profile.ram_total_gb,
                "max_local_gb": self._hw_profile.max_local_model_gb,
            },
            "assignments": dict(self._assignments),
            "init_duration_ms": round(duration, 0),
        }

        logger.info(
            f"Orchestrator initialized: {len(self._discovery.models)} models, "
            f"{len(self._assignments)} assignments ({duration:.0f}ms)"
        )
        return summary

    # ─── Model Assignment ───────────────────────────────────

    def _auto_assign(self, profiles: list[ModelCapabilityProfile]) -> None:
        """Auto-assign the best model to each agent based on capabilities."""
        if not profiles:
            logger.warning("No models available for assignment")
            return

        for agent_name, requirements in AGENT_REQUIREMENTS.items():
            # Check for manual override
            if agent_name in self._overrides:
                override_key = self._overrides[agent_name]
                self._assignments.set(
                    agent_name, override_key,
                    reason=f"Manual override: {override_key}"
                )
                continue

            # Find best model for this agent
            primary_cap = requirements["primary"]
            min_ctx = requirements["min_context"]
            prefer_rt = requirements.get("prefer_runtime", "")

            # Filter by context length and hardware
            candidates = [
                p for p in profiles
                if p.context_length >= min_ctx
                and (not prefer_rt or p.runtime == prefer_rt)
                and self._hw_can_run(p)
            ]

            if not candidates:
                # Relax hardware constraint
                candidates = [
                    p for p in profiles if p.context_length >= min_ctx
                ]

            if not candidates:
                candidates = profiles  # use whatever we have

            # Score: 70% primary capability + 30% secondary
            secondary_cap = requirements.get("secondary", primary_cap)
            best = max(
                candidates,
                key=lambda p: p.get_score_for(primary_cap) * 0.7
                + p.get_score_for(secondary_cap) * 0.3
            )

            self._assignments.set(
                agent_name, best.model_key,
                reason=f"Best {primary_cap}: {best.get_score_for(primary_cap):.0%}"
            )
            logger.info(f"Assigned {agent_name} → {best.model_key} ({primary_cap}={best.get_score_for(primary_cap):.0%})")

    def _hw_can_run(self, profile: ModelCapabilityProfile) -> bool:
        """Check if hardware can run this model locally."""
        if profile.runtime == "cloud":
            return True  # Cloud always runnable
        if not self._hw_profile:
            return True
        return self._hw_profile.can_run_locally(profile.size_gb)

    def _build_fallback_chains(self, profiles: list[ModelCapabilityProfile]) -> None:
        """Build fallback chains from capability rankings."""
        if not profiles:
            return

        # Default chain: all models ranked by overall score
        ranked = sorted(profiles, key=lambda p: p.overall_score, reverse=True)
        self.fallback.set_default_chain([p.model_key for p in ranked])

        # Per-capability chains
        for capability in ["reasoning", "coding", "speed", "analysis"]:
            cap_ranked = sorted(
                profiles,
                key=lambda p: p.get_score_for(capability),
                reverse=True,
            )
            self.fallback.set_chain(
                capability,
                [p.model_key for p in cap_ranked],
                description=f"Ranked by {capability} score",
            )

    def _register_models(self) -> None:
        """Register discovered local models with the existing ModelManager."""
        if not self._discovery:
            return

        mgr = get_model_manager()
        for model in self._discovery.models:
            if model.runtime == "local" and model.provider == "ollama":
                key = f"{model.provider}/{model.name}"
                # Only register if not already registered
                existing = [p["key"] for p in mgr.list_providers()]
                if key not in existing:
                    try:
                        config = ModelConfig(
                            provider=model.provider,
                            model_name=model.name,
                        )
                        provider = _create_provider(config)
                        mgr.register(provider)
                        logger.debug(f"Registered with ModelManager: {key}")
                    except Exception as e:
                        logger.debug(f"Could not register {key}: {e}")

    # ─── Runtime API ────────────────────────────────────────

    def get_model_for(self, agent: str) -> str:
        """Get the assigned model key for an agent."""
        # Manual override takes precedence
        if agent in self._overrides:
            return self._overrides[agent]
        return self._assignments.get(agent, self._assignments.get("default", ""))

    def override_model(self, agent: str, model_key: str) -> None:
        """Manually override the model for a specific agent."""
        self._overrides[agent] = model_key
        self._assignments.set(agent, model_key, reason=f"Manual override")
        logger.info(f"Override: {agent} → {model_key}")

    def clear_override(self, agent: str) -> None:
        """Remove a manual override."""
        self._overrides.pop(agent, None)
        # Re-run auto assignment for this agent
        if self._discovery:
            profiles = self.capability_engine.get_all_profiles()
            if profiles:
                self._auto_assign_single(agent, profiles)

    def _auto_assign_single(self, agent: str, profiles: list[ModelCapabilityProfile]) -> None:
        """Auto-assign a single agent."""
        req = AGENT_REQUIREMENTS.get(agent, AGENT_REQUIREMENTS["default"])
        primary = req["primary"]
        candidates = [p for p in profiles if self._hw_can_run(p)]
        if candidates:
            best = max(candidates, key=lambda p: p.get_score_for(primary))
            self._assignments.set(agent, best.model_key, reason=f"Auto: {primary}")

    # ─── Info ───────────────────────────────────────────────

    def get_assignments(self) -> dict:
        """Get all current agent-to-model assignments."""
        return {
            agent: {
                "model": key,
                "reason": self._assignments.get_reason(agent),
                "overridden": agent in self._overrides,
            }
            for agent, key in self._assignments.items()
        }

    def get_discovery_summary(self) -> dict:
        """Get summary of discovered models."""
        if not self._discovery:
            return {"status": "not scanned"}
        return {
            "local_models": self._discovery.local_count,
            "cloud_models": self._discovery.cloud_count,
            "total": len(self._discovery.models),
            "models": [
                {
                    "name": m.name,
                    "provider": m.provider,
                    "runtime": m.runtime,
                    "size_gb": m.size_gb,
                    "family": m.family,
                }
                for m in self._discovery.models
            ],
        }

    def get_capability_matrix(self) -> list[dict]:
        """Get the capability matrix for all models."""
        profiles = self.capability_engine.get_all_profiles()
        return [
            {
                "model": p.model_key,
                "runtime": p.runtime,
                "reasoning": f"{p.reasoning:.0%}",
                "coding": f"{p.coding:.0%}",
                "speed": f"{p.speed:.0%}",
                "analysis": f"{p.analysis:.0%}",
                "creativity": f"{p.creativity:.0%}",
                "overall": f"{p.overall_score:.0%}",
                "best_at": p.best_capability,
            }
            for p in profiles
        ]

    def get_full_status(self) -> dict:
        """Get complete orchestrator status."""
        return {
            "initialized": self._initialized,
            "assignments": self.get_assignments(),
            "discovery": self.get_discovery_summary(),
            "hardware": {
                "gpu": self._hw_profile.gpu_name if self._hw_profile and self._hw_profile.gpu_available else "None",
                "vram_gb": self._hw_profile.gpu_vram_gb if self._hw_profile else 0,
                "ram_gb": self._hw_profile.ram_total_gb if self._hw_profile else 0,
                "max_local_gb": self._hw_profile.max_local_model_gb if self._hw_profile else 0,
            },
            "fallback_chains": self.fallback.get_chains(),
            "health": self.fallback.get_health_report(),
            "overrides": dict(self._overrides),
            "capability_summary": self.capability_engine.get_summary(),
        }
