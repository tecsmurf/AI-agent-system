"""
ClipboardManager — Clipboard access and history.

Provides:
  - Get/set clipboard text
  - Clipboard history (in-memory ring buffer)
  - Clear clipboard
"""

from __future__ import annotations

import logging
import time
from collections import deque
from typing import Optional

logger = logging.getLogger("agent.desktop.clipboard")


class ClipboardManager:
    """
    Clipboard management with history tracking.

    Uses pyperclip for cross-platform clipboard access.
    Maintains an in-memory history of recent clipboard entries.
    """

    def __init__(self, history_size: int = 50):
        try:
            import pyperclip
            self._clip = pyperclip
            self._available = True
        except ImportError:
            self._clip = None
            self._available = False
            logger.warning("pyperclip not installed — clipboard unavailable")

        self._history: deque = deque(maxlen=history_size)

    @property
    def available(self) -> bool:
        return self._available

    def get_text(self) -> dict:
        """Get current clipboard text."""
        if not self._available:
            return {"success": False, "error": "pyperclip not available"}

        try:
            text = self._clip.paste()
            return {
                "success": True,
                "text": text,
                "length": len(text) if text else 0,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def set_text(self, text: str) -> dict:
        """Set clipboard text."""
        if not self._available:
            return {"success": False, "error": "pyperclip not available"}

        try:
            self._clip.copy(text)
            self._history.append({
                "text": text[:500],  # Truncate for history
                "time": time.time(),
                "length": len(text),
            })
            logger.info(f"Clipboard set ({len(text)} chars)")
            return {"success": True, "length": len(text)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_history(self, count: int = 10) -> dict:
        """Get recent clipboard history."""
        entries = list(self._history)[-count:]
        entries.reverse()
        return {
            "success": True,
            "count": len(entries),
            "entries": entries,
        }

    def clear(self) -> dict:
        """Clear the clipboard."""
        if not self._available:
            return {"success": False, "error": "pyperclip not available"}

        try:
            self._clip.copy("")
            return {"success": True, "action": "clipboard_cleared"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_status(self) -> dict:
        """Return clipboard status."""
        current = self.get_text() if self._available else {}
        return {
            "available": self._available,
            "current_length": current.get("length", 0),
            "history_size": len(self._history),
        }
