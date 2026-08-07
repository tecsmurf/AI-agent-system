"""
App — Main CustomTkinter desktop application.

Premium dark-themed AI assistant UI with:
  - Sidebar navigation (Overview, Cognitive, Metrics, Settings)
  - Chat/response area with voice & text input
  - Real-time status indicators
  - Cognitive health dashboard
  - Voice control integration
"""

from __future__ import annotations

import logging
import threading
import tkinter as tk
from datetime import datetime, timezone
from typing import Optional

try:
    import customtkinter as ctk
except ImportError:
    raise ImportError(
        "customtkinter is required for the desktop UI. "
        "Install it with: pip install customtkinter"
    )

from app.ui.theme import *
from app.ui.widgets import (
    ChatBubble, StatusIndicator, MetricCard,
    VoiceButton, CognitivePanel, SidebarButton,
)
from app.voice.agent import VoiceAgent

logger = logging.getLogger("agent.ui.app")


class AgentDesktopApp(ctk.CTk):
    """
    Main desktop application for the AI Agent System.

    Integrates voice control, chat interface, cognitive dashboard,
    and system metrics in a premium dark-themed UI.
    """

    def __init__(self, context: dict, voice_agent: VoiceAgent):
        super().__init__()

        self._ctx = context
        self._voice_agent = voice_agent
        self._current_page = "overview"

        # Window setup
        self.title("🤖 AI Agent System — Voice Assistant")
        self.geometry(f"{WINDOW_MIN_WIDTH}x{WINDOW_MIN_HEIGHT}")
        self.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.configure(fg_color=BG_PRIMARY)

        # Set dark appearance
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        # Wire voice agent callbacks
        self._wire_voice_callbacks()

        # Build UI
        self._build_title_bar()
        self._build_layout()
        self._show_page("overview")

        # Protocol for window close
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ─── Title Bar ────────────────────────────────────────────

    def _build_title_bar(self):
        """Build the custom title/status bar."""
        self._title_bar = ctk.CTkFrame(self, fg_color=BG_SECONDARY, height=50, corner_radius=0)
        self._title_bar.pack(fill="x")
        self._title_bar.pack_propagate(False)

        # Brand
        brand_label = ctk.CTkLabel(
            self._title_bar,
            text="🤖 AI Agent System",
            font=(FONT_FAMILY, FONT_SIZE_LG, "bold"),
            text_color=BRAND_LIGHT,
        )
        brand_label.pack(side="left", padx=PAD_LG)

        # Right-side status
        self._status_indicator = StatusIndicator(
            self._title_bar, status="idle", label="Ready",
        )
        self._status_indicator.pack(side="right", padx=PAD_LG)

        # Model info
        from app.config import LLM_PROVIDER, LLM_MODEL
        model_label = ctk.CTkLabel(
            self._title_bar,
            text=f"🔮 {LLM_PROVIDER}/{LLM_MODEL}",
            font=(FONT_FAMILY, FONT_SIZE_SM),
            text_color=TEXT_DIM,
        )
        model_label.pack(side="right", padx=PAD_MD)

        # Persona info
        persona_mgr = self._ctx.get("persona_mgr")
        persona_name = persona_mgr.active_name if persona_mgr else "default"
        self._persona_label = ctk.CTkLabel(
            self._title_bar,
            text=f"👤 {persona_name}",
            font=(FONT_FAMILY, FONT_SIZE_SM),
            text_color=TEXT_DIM,
        )
        self._persona_label.pack(side="right", padx=PAD_MD)

    # ─── Main Layout ─────────────────────────────────────────

    def _build_layout(self):
        """Build the main layout with sidebar and content area."""
        self._main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._main_frame.pack(fill="both", expand=True)

        # Sidebar
        self._build_sidebar()

        # Content area (right side)
        self._content_frame = ctk.CTkFrame(
            self._main_frame, fg_color=BG_PRIMARY, corner_radius=0,
        )
        self._content_frame.pack(side="right", fill="both", expand=True)

        # Chat area (main content)
        self._build_chat_area()

        # Input bar (bottom)
        self._build_input_bar()

    # ─── Sidebar ─────────────────────────────────────────────

    def _build_sidebar(self):
        """Build the sidebar navigation."""
        sidebar = ctk.CTkFrame(
            self._main_frame, fg_color=BG_SECONDARY,
            width=SIDEBAR_WIDTH, corner_radius=0,
        )
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Navigation buttons
        self._nav_buttons: dict[str, SidebarButton] = {}
        nav_items = [
            ("overview", "Overview", ICONS["home"]),
            ("cognitive", "Cognitive", ICONS["brain"]),
            ("metrics", "Metrics", ICONS["chart"]),
            ("settings", "Settings", ICONS["settings"]),
        ]

        nav_label = ctk.CTkLabel(
            sidebar, text="Navigation",
            font=(FONT_FAMILY, FONT_SIZE_XS), text_color=TEXT_MUTED,
            anchor="w",
        )
        nav_label.pack(fill="x", padx=PAD_MD, pady=(PAD_LG, PAD_XS))

        for page_id, label, icon in nav_items:
            btn = SidebarButton(
                sidebar, text=label, icon=icon,
                command=lambda p=page_id: self._show_page(p),
            )
            btn.pack(fill="x", padx=PAD_SM, pady=2)
            self._nav_buttons[page_id] = btn

        # Separator
        sep = ctk.CTkFrame(sidebar, fg_color=BORDER_DEFAULT, height=1)
        sep.pack(fill="x", padx=PAD_MD, pady=PAD_MD)

        # Voice status section
        voice_label = ctk.CTkLabel(
            sidebar, text="Voice Agent",
            font=(FONT_FAMILY, FONT_SIZE_XS), text_color=TEXT_MUTED,
            anchor="w",
        )
        voice_label.pack(fill="x", padx=PAD_MD, pady=(PAD_SM, PAD_XS))

        self._voice_status = StatusIndicator(
            sidebar, status="idle", label="Voice: Ready",
        )
        self._voice_status.pack(fill="x", padx=PAD_MD, pady=PAD_XS)

        # Whisper model info
        whisper_label = ctk.CTkLabel(
            sidebar,
            text=f"Whisper: {self._voice_agent.transcriber.model_name}",
            font=(FONT_FAMILY, FONT_SIZE_XS), text_color=TEXT_MUTED,
            anchor="w",
        )
        whisper_label.pack(fill="x", padx=PAD_MD, pady=PAD_XS)

        # Separator
        sep2 = ctk.CTkFrame(sidebar, fg_color=BORDER_DEFAULT, height=1)
        sep2.pack(fill="x", padx=PAD_MD, pady=PAD_MD)

        # Mini cognitive panel
        self._sidebar_cognitive = CognitivePanel(sidebar)
        self._sidebar_cognitive.pack(fill="x", padx=PAD_SM, pady=PAD_SM)

        # Refresh cognitive health
        self._refresh_cognitive()

    # ─── Chat Area ───────────────────────────────────────────

    def _build_chat_area(self):
        """Build the scrollable chat/response area."""
        self._chat_frame = ctk.CTkScrollableFrame(
            self._content_frame,
            fg_color=BG_PRIMARY,
            scrollbar_button_color=BG_TERTIARY,
            scrollbar_button_hover_color=BRAND_DARK,
        )
        self._chat_frame.pack(fill="both", expand=True, padx=PAD_SM, pady=PAD_SM)

        # Welcome message
        self._add_chat_message(
            sender="Agent",
            message=(
                "Welcome to the AI Agent System! 🚀\n\n"
                "I'm your voice-controlled AI assistant. "
                "Type a message or click the mic button to speak.\n\n"
                "Try: 'help' to see what I can do."
            ),
            is_user=False,
        )

    # ─── Input Bar ───────────────────────────────────────────

    def _build_input_bar(self):
        """Build the input bar with text field, mic button, and send button."""
        input_frame = ctk.CTkFrame(
            self._content_frame, fg_color=BG_SECONDARY,
            height=60, corner_radius=0,
        )
        input_frame.pack(fill="x", side="bottom")
        input_frame.pack_propagate(False)

        # Inner container for alignment
        inner = ctk.CTkFrame(input_frame, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=PAD_MD, pady=PAD_SM)

        # Text input
        self._input_field = ctk.CTkEntry(
            inner,
            placeholder_text="Type or speak a command...",
            font=(FONT_FAMILY, FONT_SIZE_MD),
            fg_color=BG_INPUT,
            text_color=TEXT_PRIMARY,
            placeholder_text_color=TEXT_MUTED,
            border_color=BORDER_DEFAULT,
            border_width=1,
            height=INPUT_HEIGHT,
            corner_radius=BUTTON_RADIUS,
        )
        self._input_field.pack(side="left", fill="x", expand=True, padx=(0, PAD_SM))
        self._input_field.bind("<Return>", self._on_enter)

        # Voice button
        self._mic_button = VoiceButton(inner, command=self._on_mic_click)
        self._mic_button.pack(side="left", padx=(0, PAD_SM))

        # Send button
        send_btn = ctk.CTkButton(
            inner, text="📤", font=(FONT_FAMILY, FONT_SIZE_XL),
            width=50, height=50,
            corner_radius=25,
            fg_color=BRAND,
            hover_color=BRAND_DARK,
            command=self._on_send,
        )
        send_btn.pack(side="left")

    # ─── Page Switching ──────────────────────────────────────

    def _show_page(self, page: str):
        """Switch to a different sidebar page."""
        # Update nav buttons
        for pid, btn in self._nav_buttons.items():
            btn.set_active(pid == page)
        self._current_page = page

        # Clear content and rebuild
        # (pages are built dynamically into the chat area)
        # The chat area always shows; side panels overlay or replace

    # ─── Chat Methods ────────────────────────────────────────

    def _add_chat_message(
        self,
        sender: str,
        message: str,
        is_user: bool = False,
        tool_used: str = "",
        confidence: float = 0.0,
    ):
        """Add a message bubble to the chat area."""
        now = datetime.now().strftime("%H:%M")
        bubble = ChatBubble(
            self._chat_frame,
            sender=sender,
            message=message,
            is_user=is_user,
            tool_used=tool_used,
            confidence=confidence,
            timestamp=now,
        )
        bubble.pack(
            fill="x",
            padx=(PAD_LG if is_user else PAD_SM, PAD_SM if is_user else PAD_LG),
            pady=PAD_XS,
            anchor="e" if is_user else "w",
        )

        # Auto-scroll to bottom
        self._chat_frame._parent_canvas.yview_moveto(1.0)

    # ─── Event Handlers ──────────────────────────────────────

    def _on_enter(self, event):
        """Handle Enter key in input field."""
        self._on_send()

    def _on_send(self):
        """Send text input to the voice agent."""
        text = self._input_field.get().strip()
        if not text:
            return

        self._input_field.delete(0, "end")
        self._add_chat_message(sender="You", message=text, is_user=True)

        # Process in background thread
        thread = threading.Thread(
            target=self._process_text_input, args=(text,), daemon=True,
        )
        thread.start()

    def _process_text_input(self, text: str):
        """Process text input through the voice agent (runs in thread)."""
        try:
            result = self._voice_agent.process_text(text)
            response = result.get("response", "No response.")
            tool = result.get("tool_used", "")
            conf = result.get("confidence", 0)
            intent = result.get("intent", "")

            # Update UI on main thread
            self.after(0, self._add_chat_message,
                "Agent", response, False, tool, conf,
            )

        except Exception as e:
            logger.error(f"Text processing error: {e}")
            self.after(0, self._add_chat_message,
                "Agent", f"Error: {e}", False,
            )

    def _on_mic_click(self):
        """Handle mic button click (push-to-talk)."""
        if self._voice_agent.is_processing:
            return

        self._mic_button.set_active(True)
        self._add_chat_message(sender="System", message="🎤 Listening...", is_user=False)

        # Capture in background
        thread = threading.Thread(
            target=self._capture_voice, daemon=True,
        )
        thread.start()

    def _capture_voice(self):
        """Capture and process voice input (runs in thread)."""
        try:
            self._voice_agent.capture_and_process()
        except Exception as e:
            logger.error(f"Voice capture error: {e}")
            self.after(0, self._add_chat_message,
                "System", f"Voice error: {e}", False,
            )
        finally:
            self.after(0, self._mic_button.set_active, False)

    # ─── Voice Agent Callbacks ───────────────────────────────

    def _wire_voice_callbacks(self):
        """Wire voice agent events to UI updates."""
        self._voice_agent.on_status_change(self._on_voice_status)
        self._voice_agent.on_transcribed(self._on_voice_transcribed)
        self._voice_agent.on_response(self._on_voice_response)
        self._voice_agent.on_speaking(self._on_voice_speaking)
        self._voice_agent.on_error(self._on_voice_error)

    def _on_voice_status(self, status: str):
        """Handle voice status changes."""
        self.after(0, self._status_indicator.set_status, status)
        self.after(0, self._voice_status.set_status, status, f"Voice: {status.title()}")

    def _on_voice_transcribed(self, text: str, confidence: float):
        """Handle transcription result."""
        self.after(0, self._add_chat_message,
            "You (voice)", text, True,
        )

    def _on_voice_response(self, result: dict):
        """Handle command result."""
        response = result.get("response", "")
        tool = result.get("tool_used", "")
        conf = result.get("confidence", 0)
        if response:
            self.after(0, self._add_chat_message,
                "Agent", response, False, tool, conf,
            )

    def _on_voice_speaking(self, text: str):
        """Handle TTS speaking event."""
        pass  # Could add a speaking indicator here

    def _on_voice_error(self, error: str):
        """Handle voice errors."""
        self.after(0, self._add_chat_message,
            "System", f"⚠ {error}", False,
        )

    # ─── Cognitive Health ─────────────────────────────────────

    def _refresh_cognitive(self):
        """Refresh the cognitive health panel."""
        meta = self._ctx.get("meta_agent")
        if meta:
            try:
                health = meta.get_cognitive_health()
                self._sidebar_cognitive.update_health(health)
            except Exception as e:
                logger.debug(f"Cognitive refresh failed: {e}")

    # ─── Cleanup ─────────────────────────────────────────────

    def _on_close(self):
        """Handle window close."""
        self._voice_agent.stop()
        self.destroy()


def launch_desktop_app(context: dict):
    """
    Launch the desktop application.

    Args:
        context: The full agent system context from build_agent()
    """
    from app.config import (
        WHISPER_MODEL, VOICE_LANGUAGE, VOICE_MODE,
        VOICE_SILENCE_THRESHOLD, VOICE_RECORD_SECONDS,
        VOICE_TTS_RATE, VOICE_TTS_VOLUME, VOICE_WAKE_WORD,
    )

    # Create voice agent
    voice_agent = VoiceAgent(
        context=context,
        whisper_model=WHISPER_MODEL,
        language=VOICE_LANGUAGE,
        voice_mode=VOICE_MODE,
        silence_threshold=VOICE_SILENCE_THRESHOLD,
        record_seconds=VOICE_RECORD_SECONDS,
        tts_rate=VOICE_TTS_RATE,
        tts_volume=VOICE_TTS_VOLUME,
        wake_word=VOICE_WAKE_WORD,
    )

    # Start voice agent
    voice_agent.start()

    # Create and run app
    app = AgentDesktopApp(context, voice_agent)
    app.mainloop()
