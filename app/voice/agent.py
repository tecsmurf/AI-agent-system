"""
VoiceAgent — Pipeline coordinator for voice-controlled AI assistant.

Manages the full pipeline:
  Microphone → Whisper STT → Commander → Agent System → pyttsx3 TTS

Runs in a background thread so the UI stays responsive.
Provides event callbacks for UI updates.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Callable, Optional

import numpy as np

from app.voice.listener import MicrophoneListener
from app.voice.transcriber import WhisperTranscriber
from app.voice.speaker import VoiceSpeaker
from app.voice.commander import VoiceCommander

logger = logging.getLogger("agent.voice.agent")


class VoiceAgent:
    """
    The top-level voice assistant that coordinates:
    - Listening (microphone capture)
    - Transcription (Whisper STT)
    - Command routing (to all agent subsystems)
    - Speaking (pyttsx3 TTS)

    Provides callbacks for UI integration.
    """

    def __init__(
        self,
        context: dict,
        whisper_model: str = "base",
        language: str = "en",
        voice_mode: str = "push_to_talk",
        silence_threshold: int = 500,
        record_seconds: float = 5.0,
        tts_rate: int = 175,
        tts_volume: float = 0.9,
        wake_word: str = "hey agent",
    ):
        # Subsystems
        self.listener = MicrophoneListener(
            silence_threshold=silence_threshold,
            record_seconds=record_seconds,
            mode=voice_mode,
            wake_word=wake_word,
        )
        self.transcriber = WhisperTranscriber(
            model_name=whisper_model,
            language=language,
        )
        self.speaker = VoiceSpeaker(
            rate=tts_rate,
            volume=tts_volume,
        )
        self.commander = VoiceCommander(context)

        # State
        self._is_active = False
        self._is_processing = False
        self._conversation_history: list[dict] = []
        self._lock = threading.Lock()

        # Event callbacks (set by UI)
        self._on_listening: Optional[Callable] = None
        self._on_transcribed: Optional[Callable] = None
        self._on_processing: Optional[Callable] = None
        self._on_response: Optional[Callable] = None
        self._on_speaking: Optional[Callable] = None
        self._on_error: Optional[Callable] = None
        self._on_status_change: Optional[Callable] = None

    # ─── Event Registration ────────────────────────────────────

    def on_listening(self, callback: Callable):
        """Register callback: called when mic starts capturing."""
        self._on_listening = callback
        return self

    def on_transcribed(self, callback: Callable[[str, float], None]):
        """Register callback: called with (text, confidence) after transcription."""
        self._on_transcribed = callback
        return self

    def on_processing(self, callback: Callable[[str], None]):
        """Register callback: called with intent while processing command."""
        self._on_processing = callback
        return self

    def on_response(self, callback: Callable[[dict], None]):
        """Register callback: called with full result dict after execution."""
        self._on_response = callback
        return self

    def on_speaking(self, callback: Callable[[str], None]):
        """Register callback: called with text being spoken."""
        self._on_speaking = callback
        return self

    def on_error(self, callback: Callable[[str], None]):
        """Register callback: called on errors."""
        self._on_error = callback
        return self

    def on_status_change(self, callback: Callable[[str], None]):
        """Register callback: called when status changes (idle, listening, processing, speaking)."""
        self._on_status_change = callback
        return self

    # ─── Lifecycle ────────────────────────────────────────────

    def start(self):
        """Start the voice agent (speaker thread + listener)."""
        self._is_active = True
        self.speaker.start()

        if self.listener.mode == "continuous":
            self.listener.start_listening(self._on_audio_captured)

        self._emit_status("idle")
        logger.info("Voice agent started")

    def stop(self):
        """Stop the voice agent gracefully."""
        self._is_active = False
        self.listener.stop_listening()
        self.speaker.stop()
        self._emit_status("stopped")
        logger.info("Voice agent stopped")

    def pause(self):
        """Pause voice listening."""
        self.listener.stop_listening()
        self._emit_status("paused")

    def resume(self):
        """Resume voice listening."""
        if self.listener.mode == "continuous":
            self.listener.start_listening(self._on_audio_captured)
        self._emit_status("idle")

    # ─── Voice Input ──────────────────────────────────────────

    def capture_and_process(self):
        """
        Push-to-talk: capture one utterance and process it.

        Call this when the user presses the mic button.
        Runs transcription and command execution in a background thread.
        """
        if self._is_processing:
            logger.debug("Already processing, ignoring capture request")
            return

        self._emit_status("listening")
        if self._on_listening:
            self._on_listening()

        # Capture in background thread to avoid UI freeze
        thread = threading.Thread(target=self._capture_pipeline, daemon=True)
        thread.start()

    def _capture_pipeline(self):
        """Full capture → transcribe → process pipeline (runs in thread)."""
        try:
            # Step 1: Capture audio
            audio = self.listener.capture_once()
            if audio is None:
                self._emit_status("idle")
                return

            # Step 2: Transcribe
            self._process_audio(audio)

        except Exception as e:
            logger.error(f"Capture pipeline error: {e}")
            if self._on_error:
                self._on_error(str(e))
            self._emit_status("idle")

    def _on_audio_captured(self, audio: np.ndarray):
        """Callback from continuous listener when audio is captured."""
        if not self._is_active or self._is_processing:
            return

        # Process in background thread
        thread = threading.Thread(
            target=self._process_audio, args=(audio,), daemon=True,
        )
        thread.start()

    def _process_audio(self, audio: np.ndarray):
        """Transcribe audio and process the command."""
        with self._lock:
            if self._is_processing:
                return
            self._is_processing = True

        try:
            self._emit_status("transcribing")

            # Transcribe
            transcript = self.transcriber.transcribe(audio)
            text = transcript.get("text", "").strip()
            confidence = transcript.get("confidence", 0)

            if not text:
                logger.debug("Empty transcription, ignoring")
                self._emit_status("idle")
                return

            logger.info(f"Transcribed: '{text}' (conf={confidence:.2f})")
            if self._on_transcribed:
                self._on_transcribed(text, confidence)

            # Process the text command
            self.process_text(text)

        except Exception as e:
            logger.error(f"Audio processing error: {e}")
            if self._on_error:
                self._on_error(str(e))
            self._emit_status("idle")
        finally:
            self._is_processing = False

    # ─── Text Input ───────────────────────────────────────────

    def process_text(self, text: str) -> dict:
        """
        Process a text command (from typing or transcription).

        This is the main entry point for both voice and text input.
        """
        self._emit_status("processing")
        if self._on_processing:
            self._on_processing(text)

        # Route through commander
        result = self.commander.process(text)

        # Add to conversation history
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user": text,
            "response": result.get("response", ""),
            "speak_text": result.get("speak_text", ""),
            "intent": result.get("intent", "unknown"),
            "success": result.get("success", True),
        }
        self._conversation_history.append(entry)

        # Emit response
        if self._on_response:
            self._on_response(result)

        # Speak the response
        speak_text = result.get("speak_text", "")
        if speak_text:
            self._emit_status("speaking")
            if self._on_speaking:
                self._on_speaking(speak_text)
            self.speaker.speak(speak_text)

        # Handle special actions
        if result.get("exit"):
            self.stop()
            return result
        if result.get("pause_voice"):
            self.pause()
        if result.get("resume_voice"):
            self.resume()

        self._emit_status("idle")
        return result

    # ─── Status ───────────────────────────────────────────────

    def _emit_status(self, status: str):
        """Emit a status change event."""
        if self._on_status_change:
            self._on_status_change(status)

    @property
    def is_active(self) -> bool:
        return self._is_active

    @property
    def is_processing(self) -> bool:
        return self._is_processing

    def get_conversation_history(self) -> list[dict]:
        """Return conversation history."""
        return self._conversation_history[-100:]

    def get_status(self) -> dict:
        """Full status report."""
        return {
            "active": self._is_active,
            "processing": self._is_processing,
            "listener": self.listener.get_status(),
            "transcriber": self.transcriber.get_status(),
            "speaker": self.speaker.get_status(),
            "commander": self.commander.get_stats(),
            "conversation_length": len(self._conversation_history),
        }

    def get_stats(self) -> dict:
        """Summary stats for display."""
        return {
            "total_conversations": len(self._conversation_history),
            "is_active": self._is_active,
            "whisper_model": self.transcriber.model_name,
            "whisper_loaded": self.transcriber.is_loaded,
            "voice_mode": self.listener.mode,
            "tts_rate": self.speaker.rate,
            **self.commander.get_stats(),
        }
