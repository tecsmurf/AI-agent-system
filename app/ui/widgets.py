"""
Widgets — Reusable CustomTkinter UI components.

Custom widgets for the AI Agent System desktop UI:
  - ChatBubble: Message bubble with metadata
  - StatusIndicator: Colored status dot
  - MetricCard: Value + label card
  - VoiceButton: Animated mic toggle
  - CognitivePanel: Mini health dashboard
  - ToolBadge: Tool name + confidence badge
"""

from __future__ import annotations

import tkinter as tk
from typing import Optional

try:
    import customtkinter as ctk
except ImportError:
    raise ImportError(
        "customtkinter is required for the desktop UI. "
        "Install it with: pip install customtkinter"
    )

from app.ui.theme import *


class ChatBubble(ctk.CTkFrame):
    """A chat message bubble with sender, text, and metadata."""

    def __init__(
        self,
        master,
        sender: str = "Agent",
        message: str = "",
        tool_used: str = "",
        confidence: float = 0.0,
        is_user: bool = False,
        timestamp: str = "",
        **kwargs,
    ):
        bg = BG_TERTIARY if is_user else BG_CARD
        super().__init__(master, fg_color=bg, corner_radius=CORNER_RADIUS, **kwargs)

        # Sender label
        sender_color = ACCENT if is_user else BRAND
        sender_label = ctk.CTkLabel(
            self, text=f"{'👤' if is_user else '🤖'} {sender}",
            font=(FONT_FAMILY, FONT_SIZE_SM, "bold"),
            text_color=sender_color, anchor="w",
        )
        sender_label.pack(fill="x", padx=PAD_MD, pady=(PAD_SM, 0))

        # Message text
        msg_label = ctk.CTkLabel(
            self, text=message, font=(FONT_FAMILY, FONT_SIZE_MD),
            text_color=TEXT_PRIMARY, anchor="w", justify="left",
            wraplength=500,
        )
        msg_label.pack(fill="x", padx=PAD_MD, pady=(PAD_XS, PAD_SM))

        # Metadata row
        if tool_used or confidence > 0:
            meta_frame = ctk.CTkFrame(self, fg_color="transparent")
            meta_frame.pack(fill="x", padx=PAD_MD, pady=(0, PAD_SM))

            if tool_used:
                tool_badge = ToolBadge(meta_frame, tool=tool_used, confidence=confidence)
                tool_badge.pack(side="left", padx=(0, PAD_SM))

            if timestamp:
                time_label = ctk.CTkLabel(
                    meta_frame, text=timestamp,
                    font=(FONT_FAMILY, FONT_SIZE_XS),
                    text_color=TEXT_MUTED,
                )
                time_label.pack(side="right")


class StatusIndicator(ctk.CTkFrame):
    """Colored dot with status label."""

    def __init__(
        self,
        master,
        status: str = "idle",
        label: str = "",
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)

        color = STATUS_COLORS.get(status, TEXT_DIM)

        # Dot
        self._dot = ctk.CTkLabel(
            self, text="●", font=(FONT_FAMILY, FONT_SIZE_MD),
            text_color=color, width=20,
        )
        self._dot.pack(side="left")

        # Label
        display_label = label or status.replace("_", " ").title()
        self._label = ctk.CTkLabel(
            self, text=display_label,
            font=(FONT_FAMILY, FONT_SIZE_SM),
            text_color=TEXT_SECONDARY,
        )
        self._label.pack(side="left", padx=(PAD_XS, 0))

        self._status = status

    def set_status(self, status: str, label: str = ""):
        """Update the status indicator."""
        self._status = status
        color = STATUS_COLORS.get(status, TEXT_DIM)
        self._dot.configure(text_color=color)
        if label:
            self._label.configure(text=label)
        else:
            self._label.configure(text=status.replace("_", " ").title())


class MetricCard(ctk.CTkFrame):
    """Value + label metric card with optional trend."""

    def __init__(
        self,
        master,
        label: str = "",
        value: str = "0",
        icon: str = "",
        color: str = BRAND,
        **kwargs,
    ):
        super().__init__(master, fg_color=BG_CARD, corner_radius=CORNER_RADIUS, **kwargs)

        # Icon + Value
        value_text = f"{icon} {value}" if icon else value
        self._value_label = ctk.CTkLabel(
            self, text=value_text,
            font=(FONT_FAMILY, FONT_SIZE_XL, "bold"),
            text_color=color,
        )
        self._value_label.pack(padx=PAD_MD, pady=(PAD_MD, PAD_XS))

        # Label
        self._name_label = ctk.CTkLabel(
            self, text=label,
            font=(FONT_FAMILY, FONT_SIZE_SM),
            text_color=TEXT_SECONDARY,
        )
        self._name_label.pack(padx=PAD_MD, pady=(0, PAD_MD))

    def set_value(self, value: str, icon: str = ""):
        """Update the displayed value."""
        text = f"{icon} {value}" if icon else value
        self._value_label.configure(text=text)


class VoiceButton(ctk.CTkButton):
    """Animated microphone toggle button."""

    def __init__(
        self,
        master,
        command=None,
        **kwargs,
    ):
        super().__init__(
            master,
            text="🎤",
            font=(FONT_FAMILY, FONT_SIZE_XL),
            width=50, height=50,
            corner_radius=25,
            fg_color=BG_CARD,
            hover_color=BRAND_DARK,
            border_color=BORDER_DEFAULT,
            border_width=2,
            command=command,
            **kwargs,
        )
        self._is_active = False
        self._pulse_id = None

    def set_active(self, active: bool):
        """Toggle active state (changes appearance)."""
        self._is_active = active
        if active:
            self.configure(
                fg_color=BRAND,
                border_color=BRAND_LIGHT,
                text="🎤",
            )
            self._start_pulse()
        else:
            self.configure(
                fg_color=BG_CARD,
                border_color=BORDER_DEFAULT,
                text="🎤",
            )
            self._stop_pulse()

    def _start_pulse(self):
        """Simple pulse animation when recording."""
        self._pulse_step = 0
        self._pulse()

    def _pulse(self):
        """Alternate border color for pulse effect."""
        if not self._is_active:
            return
        colors = [BRAND_LIGHT, ACCENT_LIGHT, BRAND_LIGHT, BRAND]
        idx = self._pulse_step % len(colors)
        self.configure(border_color=colors[idx])
        self._pulse_step += 1
        self._pulse_id = self.after(400, self._pulse)

    def _stop_pulse(self):
        """Stop pulse animation."""
        if self._pulse_id:
            self.after_cancel(self._pulse_id)
            self._pulse_id = None


class CognitivePanel(ctk.CTkFrame):
    """Mini cognitive health dashboard panel."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=BG_CARD, corner_radius=CORNER_RADIUS, **kwargs)

        title = ctk.CTkLabel(
            self, text="🧠 Cognitive Health",
            font=(FONT_FAMILY, FONT_SIZE_MD, "bold"),
            text_color=BRAND, anchor="w",
        )
        title.pack(fill="x", padx=PAD_MD, pady=(PAD_MD, PAD_SM))

        self._indicators: dict[str, StatusIndicator] = {}
        self._overall = StatusIndicator(self, status="healthy", label="Overall: Healthy")
        self._overall.pack(fill="x", padx=PAD_MD, pady=PAD_XS)

    def update_health(self, health: dict):
        """Update the panel with cognitive health data."""
        overall = health.get("overall_status", "unknown")
        self._overall.set_status(overall, f"Overall: {overall.title()}")

        # Clear old indicators
        for widget in self._indicators.values():
            widget.destroy()
        self._indicators.clear()

        # Add subsystem indicators
        for name, data in health.get("subsystems", {}).items():
            status = data.get("status", "unknown")
            display = name.replace("_", " ").title()
            indicator = StatusIndicator(self, status=status, label=display)
            indicator.pack(fill="x", padx=PAD_MD, pady=PAD_XS)
            self._indicators[name] = indicator


class ToolBadge(ctk.CTkFrame):
    """Small colored badge showing tool name + confidence."""

    def __init__(
        self,
        master,
        tool: str = "",
        confidence: float = 0.0,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)

        # Determine color by confidence
        if confidence >= 0.7:
            color = SUCCESS
        elif confidence >= 0.4:
            color = WARN
        else:
            color = ERROR

        tool_label = ctk.CTkLabel(
            self, text=f"⚙ {tool}",
            font=(FONT_MONO, FONT_SIZE_XS),
            text_color=ACCENT,
        )
        tool_label.pack(side="left")

        if confidence > 0:
            conf_label = ctk.CTkLabel(
                self, text=f" {confidence:.0%}",
                font=(FONT_MONO, FONT_SIZE_XS),
                text_color=color,
            )
            conf_label.pack(side="left")


class SidebarButton(ctk.CTkButton):
    """Styled sidebar navigation button."""

    def __init__(self, master, text: str, icon: str = "", command=None, **kwargs):
        display = f"{icon}  {text}" if icon else text
        super().__init__(
            master,
            text=display,
            font=(FONT_FAMILY, FONT_SIZE_MD),
            anchor="w",
            height=40,
            corner_radius=BUTTON_RADIUS,
            fg_color="transparent",
            hover_color=BG_HOVER,
            text_color=TEXT_SECONDARY,
            command=command,
            **kwargs,
        )
        self._active = False

    def set_active(self, active: bool):
        """Set active state."""
        self._active = active
        if active:
            self.configure(
                fg_color=BG_HOVER,
                text_color=BRAND_LIGHT,
            )
        else:
            self.configure(
                fg_color="transparent",
                text_color=TEXT_SECONDARY,
            )
