"""
VoiceProfile — Per-user voice configuration profiles.

Stores voice preferences (TTS voice, speed, volume, pitch) per user,
allowing Jarvis to remember and switch between different voice configurations.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field, asdict
from typing import Optional

logger = logging.getLogger("agent.voice.profiles")


@dataclass
class VoiceProfile:
    """
    A voice configuration profile.

    Stores TTS preferences for a specific user or context.
    """
    name: str                           # Profile name (e.g., "default", "user_aditya")
    voice_id: str = ""                  # TTS voice identifier
    voice_index: int = 0                # Voice index for pyttsx3
    rate: int = 175                     # Speech rate (words per minute)
    volume: float = 0.9                 # Volume (0.0 - 1.0)
    pitch: float = 1.0                  # Pitch modifier (0.5 - 2.0)
    language: str = "en"                # Language code
    greeting: str = "Hello, I'm Jarvis. How can I help you?"
    farewell: str = "Goodbye."
    error_phrase: str = "I'm sorry, I encountered an error."
    thinking_phrase: str = "Let me think about that."
    confirmation_phrase: str = "Done."
    description: str = ""               # Human-readable description
    is_default: bool = False            # Whether this is the default profile

    def validate(self) -> list[str]:
        """Validate profile settings, return list of issues."""
        issues = []
        if not self.name:
            issues.append("Profile name is required")
        if self.rate < 50 or self.rate > 400:
            issues.append(f"Rate {self.rate} out of range (50-400)")
        if self.volume < 0.0 or self.volume > 1.0:
            issues.append(f"Volume {self.volume} out of range (0.0-1.0)")
        if self.pitch < 0.5 or self.pitch > 2.0:
            issues.append(f"Pitch {self.pitch} out of range (0.5-2.0)")
        return issues


# ── Built-in profiles ────────────────────────────────────────────

BUILTIN_PROFILES = {
    "default": VoiceProfile(
        name="default",
        rate=175,
        volume=0.9,
        pitch=1.0,
        description="Default Jarvis voice",
        is_default=True,
    ),
    "fast": VoiceProfile(
        name="fast",
        rate=250,
        volume=0.9,
        pitch=1.0,
        description="Fast speech for quick interactions",
    ),
    "slow": VoiceProfile(
        name="slow",
        rate=120,
        volume=0.95,
        pitch=0.9,
        description="Slow, clear speech for complex explanations",
    ),
    "quiet": VoiceProfile(
        name="quiet",
        rate=160,
        volume=0.4,
        pitch=1.0,
        description="Quiet voice for shared spaces",
    ),
    "announcement": VoiceProfile(
        name="announcement",
        rate=150,
        volume=1.0,
        pitch=1.1,
        description="Clear, authoritative voice for announcements",
    ),
}


class VoiceProfileManager:
    """
    Manages voice profiles for the TTS system.

    Supports built-in profiles, custom profiles, persistence to disk,
    and runtime switching between profiles.

    Usage:
        manager = VoiceProfileManager()
        profile = manager.get_profile("fast")
        manager.set_active("fast")

        # Create custom profile
        manager.create_profile("custom", rate=200, volume=0.8)
    """

    def __init__(self, profiles_dir: str = "data/voice_profiles"):
        self._profiles: dict[str, VoiceProfile] = {}
        self._active_profile_name: str = "default"
        self._profiles_dir = profiles_dir

        # Load built-in profiles
        for name, profile in BUILTIN_PROFILES.items():
            self._profiles[name] = profile

        # Load custom profiles from disk
        self._load_custom_profiles()

        logger.info(
            f"VoiceProfileManager initialized: "
            f"{len(self._profiles)} profiles available"
        )

    def _load_custom_profiles(self):
        """Load custom profiles from the profiles directory."""
        if not os.path.exists(self._profiles_dir):
            return

        for filename in os.listdir(self._profiles_dir):
            if not filename.endswith(".json"):
                continue

            filepath = os.path.join(self._profiles_dir, filename)
            try:
                with open(filepath, "r") as f:
                    data = json.load(f)
                    profile = VoiceProfile(**data)
                    self._profiles[profile.name] = profile
                    logger.debug(f"Loaded custom profile: {profile.name}")
            except Exception as e:
                logger.warning(f"Failed to load profile {filename}: {e}")

    def save_profile(self, profile: VoiceProfile):
        """Save a profile to disk."""
        os.makedirs(self._profiles_dir, exist_ok=True)
        filepath = os.path.join(self._profiles_dir, f"{profile.name}.json")
        try:
            with open(filepath, "w") as f:
                json.dump(asdict(profile), f, indent=2)
            logger.info(f"Saved profile: {profile.name}")
        except Exception as e:
            logger.error(f"Failed to save profile {profile.name}: {e}")

    def create_profile(
        self,
        name: str,
        rate: int = 175,
        volume: float = 0.9,
        pitch: float = 1.0,
        voice_index: int = 0,
        language: str = "en",
        description: str = "",
        save: bool = True,
    ) -> VoiceProfile:
        """
        Create a new voice profile.

        Args:
            name: Profile name.
            rate: Speech rate.
            volume: Volume level.
            pitch: Pitch modifier.
            voice_index: TTS voice index.
            language: Language code.
            description: Description.
            save: Whether to persist to disk.

        Returns:
            The created VoiceProfile.
        """
        profile = VoiceProfile(
            name=name,
            rate=rate,
            volume=volume,
            pitch=pitch,
            voice_index=voice_index,
            language=language,
            description=description or f"Custom profile: {name}",
        )

        issues = profile.validate()
        if issues:
            logger.warning(f"Profile validation issues: {issues}")

        self._profiles[name] = profile
        if save:
            self.save_profile(profile)

        logger.info(f"Created profile: {name}")
        return profile

    def delete_profile(self, name: str) -> bool:
        """Delete a custom profile (built-in profiles cannot be deleted)."""
        if name in BUILTIN_PROFILES:
            logger.warning(f"Cannot delete built-in profile: {name}")
            return False

        if name not in self._profiles:
            return False

        del self._profiles[name]

        # Remove from disk
        filepath = os.path.join(self._profiles_dir, f"{name}.json")
        if os.path.exists(filepath):
            os.remove(filepath)

        # Reset active profile if deleted
        if self._active_profile_name == name:
            self._active_profile_name = "default"

        logger.info(f"Deleted profile: {name}")
        return True

    def get_profile(self, name: str) -> Optional[VoiceProfile]:
        """Get a profile by name."""
        return self._profiles.get(name)

    def set_active(self, name: str) -> bool:
        """
        Set the active voice profile.

        Args:
            name: Profile name to activate.

        Returns:
            True if profile was activated.
        """
        if name not in self._profiles:
            logger.error(f"Profile not found: {name}")
            return False

        self._active_profile_name = name
        logger.info(f"Active profile: {name}")
        return True

    @property
    def active_profile(self) -> VoiceProfile:
        """Get the currently active profile."""
        return self._profiles.get(
            self._active_profile_name,
            BUILTIN_PROFILES["default"],
        )

    def list_profiles(self) -> list[dict]:
        """List all available profiles."""
        return [
            {
                "name": p.name,
                "rate": p.rate,
                "volume": p.volume,
                "pitch": p.pitch,
                "language": p.language,
                "description": p.description,
                "is_default": p.is_default,
                "is_active": p.name == self._active_profile_name,
                "is_builtin": p.name in BUILTIN_PROFILES,
            }
            for p in self._profiles.values()
        ]

    def apply_to_speaker(self, speaker) -> bool:
        """
        Apply the active profile's settings to a VoiceSpeaker.

        Args:
            speaker: VoiceSpeaker instance.

        Returns:
            True if applied successfully.
        """
        profile = self.active_profile
        try:
            speaker.set_rate(profile.rate)
            speaker.set_volume(profile.volume)
            if hasattr(speaker, "set_voice"):
                speaker.set_voice(profile.voice_index)
            logger.info(f"Applied profile '{profile.name}' to speaker")
            return True
        except Exception as e:
            logger.error(f"Failed to apply profile: {e}")
            return False

    def get_status(self) -> dict:
        """Return profile manager status."""
        return {
            "total_profiles": len(self._profiles),
            "active_profile": self._active_profile_name,
            "builtin_count": len(BUILTIN_PROFILES),
            "custom_count": len(self._profiles) - len(BUILTIN_PROFILES),
        }
