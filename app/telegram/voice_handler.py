"""
TelegramVoiceHandler — Voice message transcription for Telegram.

Receives voice messages, downloads them, converts OGG→WAV,
transcribes with Whisper, and routes through VoiceCommander.
"""

from __future__ import annotations

import logging
import os
import tempfile
from typing import Optional

logger = logging.getLogger("agent.telegram.voice")


class TelegramVoiceHandler:
    """
    Handle Telegram voice messages.

    Pipeline: Download OGG → Convert to WAV → Whisper STT → Commander → Reply
    """

    def __init__(self, context: dict, allowed_users: Optional[set] = None):
        self._ctx = context
        self._allowed_users = allowed_users or set()
        self._commander = None
        self._transcriber = None

    def _get_commander(self):
        """Lazy-load the VoiceCommander."""
        if self._commander is None:
            from app.voice.commander import VoiceCommander
            self._commander = VoiceCommander(self._ctx)
        return self._commander

    def _get_transcriber(self):
        """Lazy-load the WhisperTranscriber."""
        if self._transcriber is None:
            from app.voice.transcriber import WhisperTranscriber
            from app.config import WHISPER_MODEL, VOICE_LANGUAGE
            self._transcriber = WhisperTranscriber(
                model_name=WHISPER_MODEL,
                language=VOICE_LANGUAGE,
            )
        return self._transcriber

    def _is_authorized(self, user_id: int) -> bool:
        """Check if user is whitelisted."""
        if not self._allowed_users:
            return True
        return user_id in self._allowed_users

    def _convert_ogg_to_wav(self, ogg_path: str) -> Optional[str]:
        """Convert OGG audio to WAV format."""
        wav_path = ogg_path.replace(".ogg", ".wav")

        # Try pydub first
        try:
            from pydub import AudioSegment
            audio = AudioSegment.from_ogg(ogg_path)
            audio = audio.set_frame_rate(16000).set_channels(1)
            audio.export(wav_path, format="wav")
            return wav_path
        except ImportError:
            pass

        # Try ffmpeg directly
        try:
            import subprocess
            result = subprocess.run(
                ["ffmpeg", "-y", "-i", ogg_path, "-ar", "16000", "-ac", "1", wav_path],
                capture_output=True, timeout=30,
            )
            if result.returncode == 0:
                return wav_path
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        # Try scipy/soundfile
        try:
            import soundfile as sf
            data, sr = sf.read(ogg_path)
            sf.write(wav_path, data, 16000)
            return wav_path
        except (ImportError, Exception):
            pass

        logger.error("Cannot convert OGG→WAV: install pydub or ffmpeg")
        return None

    async def handle(self, update, context):
        """
        Handle incoming voice/audio message.

        Downloads, converts, transcribes, processes, and replies.
        """
        user = update.effective_user
        if not self._is_authorized(user.id):
            return

        voice = update.message.voice or update.message.audio
        if not voice:
            return

        logger.info(f"Voice message from {user.first_name} ({voice.duration}s)")

        try:
            # Step 1: Download the voice file
            file = await context.bot.get_file(voice.file_id)
            with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
                ogg_path = tmp.name
            await file.download_to_drive(ogg_path)

            # Step 2: Convert OGG to WAV
            wav_path = self._convert_ogg_to_wav(ogg_path)
            if not wav_path:
                await update.message.reply_text(
                    "⚠ Could not convert voice message. Install pydub or ffmpeg."
                )
                return

            # Step 3: Transcribe with Whisper
            transcriber = self._get_transcriber()

            import numpy as np
            try:
                import scipy.io.wavfile as wavfile
                sr, audio_data = wavfile.read(wav_path)
                if audio_data.dtype != np.float32:
                    audio_data = audio_data.astype(np.float32) / 32768.0
            except Exception as e:
                await update.message.reply_text(f"⚠ Audio read error: {e}")
                return

            transcript = transcriber.transcribe(audio_data)
            text = transcript.get("text", "").strip()
            confidence = transcript.get("confidence", 0)

            if not text:
                await update.message.reply_text("🔇 Could not understand the voice message.")
                return

            # Step 4: Route through commander
            await update.message.reply_text(f"🎤 *Heard:* _{text}_", parse_mode="Markdown")

            commander = self._get_commander()
            result = commander.process(text)
            response = result.get("response", "No response.")
            intent = result.get("intent", "unknown")

            msg = f"*{intent.upper()}*\n\n{response[:4000]}"
            await update.message.reply_text(msg, parse_mode="Markdown")

        except Exception as e:
            logger.error(f"Voice handler error: {e}")
            await update.message.reply_text(f"❌ Voice processing error: {str(e)[:200]}")
        finally:
            # Cleanup temp files
            for path in [ogg_path, wav_path]:
                try:
                    if path and os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass

    def get_status(self) -> dict:
        """Return voice handler status."""
        return {
            "transcriber_loaded": self._transcriber is not None and self._transcriber.is_loaded,
            "commander_loaded": self._commander is not None,
        }
