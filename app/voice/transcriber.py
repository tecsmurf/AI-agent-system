"""
Transcriber — Whisper-based local speech-to-text.

Loads a Whisper model locally and transcribes audio arrays to text.
Supports model size selection, language detection, and confidence scores.
"""

from __future__ import annotations

import logging
import threading
from typing import Optional

import numpy as np

logger = logging.getLogger("agent.voice.transcriber")


class WhisperTranscriber:
    """
    Local speech-to-text using OpenAI Whisper.

    Loads the model lazily on first transcription to avoid slow startup.
    Thread-safe model access for concurrent transcriptions.
    """

    def __init__(
        self,
        model_name: str = "base",
        language: str = "en",
        device: str = "cpu",
    ):
        self.model_name = model_name
        self.language = language
        self.device = device

        self._model = None
        self._lock = threading.Lock()
        self._loaded = False

    def _ensure_model(self):
        """Lazy-load the Whisper model on first use."""
        if self._model is not None:
            return

        with self._lock:
            if self._model is not None:
                return

            try:
                import whisper
                logger.info(f"Loading Whisper model: {self.model_name}...")
                self._model = whisper.load_model(
                    self.model_name, device=self.device,
                )
                self._loaded = True
                logger.info(f"Whisper model '{self.model_name}' loaded successfully")
            except ImportError:
                raise ImportError(
                    "openai-whisper is required for voice transcription. "
                    "Install it with: pip install openai-whisper"
                )

    def transcribe(self, audio: np.ndarray) -> dict:
        """
        Transcribe audio array to text.

        Args:
            audio: numpy float32 array of audio samples (16kHz mono).

        Returns:
            dict with keys: text, language, confidence, segments
        """
        self._ensure_model()

        try:
            # Whisper expects float32 numpy array
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)

            # Run transcription
            result = self._model.transcribe(
                audio,
                language=self.language,
                fp16=False,  # CPU-safe
            )

            text = result.get("text", "").strip()
            language = result.get("language", self.language)

            # Calculate average confidence from segments
            segments = result.get("segments", [])
            if segments:
                avg_confidence = sum(
                    seg.get("avg_logprob", -1.0) for seg in segments
                ) / len(segments)
                # Convert log probability to 0-1 confidence
                confidence = min(1.0, max(0.0, 1.0 + avg_confidence))
            else:
                confidence = 0.5

            logger.debug(
                f"Transcribed: '{text[:60]}...' "
                f"(conf={confidence:.2f}, lang={language})"
            )

            return {
                "text": text,
                "language": language,
                "confidence": confidence,
                "segments": [
                    {
                        "text": s.get("text", ""),
                        "start": s.get("start", 0),
                        "end": s.get("end", 0),
                    }
                    for s in segments
                ],
            }

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return {
                "text": "",
                "language": self.language,
                "confidence": 0.0,
                "segments": [],
                "error": str(e),
            }

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def get_status(self) -> dict:
        """Return transcriber status."""
        return {
            "model": self.model_name,
            "language": self.language,
            "device": self.device,
            "loaded": self._loaded,
        }
