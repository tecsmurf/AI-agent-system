"""
WindowManager — Window management for desktop automation.

Provides:
  - List all visible windows with titles and PIDs
  - Focus, minimize, maximize, restore, close windows
  - Resize and move windows
  - Fuzzy window title matching
"""

from __future__ import annotations

import logging
import re
from typing import Optional

logger = logging.getLogger("agent.desktop.windows")


class WindowManager:
    """
    Manage desktop windows using pygetwindow.

    Falls back gracefully when pygetwindow is not available.
    Uses fuzzy matching to find windows by partial title.
    """

    def __init__(self):
        try:
            import pygetwindow as gw
            self._gw = gw
            self._available = True
        except ImportError:
            self._gw = None
            self._available = False
            logger.warning("pygetwindow not installed — window management unavailable")

    @property
    def available(self) -> bool:
        return self._available

    def _find_window(self, title_pattern: str):
        """Find a window by fuzzy title match."""
        if not self._available:
            return None

        pattern = title_pattern.strip().lower()
        all_windows = self._gw.getAllWindows()

        # Exact match first
        for win in all_windows:
            if win.title.lower() == pattern:
                return win

        # Partial match
        for win in all_windows:
            if pattern in win.title.lower():
                return win

        # Regex match
        try:
            regex = re.compile(pattern, re.IGNORECASE)
            for win in all_windows:
                if regex.search(win.title):
                    return win
        except re.error:
            pass

        return None

    def list_windows(self) -> dict:
        """List all visible windows."""
        if not self._available:
            return {"success": False, "error": "pygetwindow not available", "windows": []}

        windows = []
        for win in self._gw.getAllWindows():
            if win.title.strip():  # Skip empty-title windows
                windows.append({
                    "title": win.title,
                    "left": win.left,
                    "top": win.top,
                    "width": win.width,
                    "height": win.height,
                    "visible": win.visible,
                    "minimized": win.isMinimized,
                    "maximized": win.isMaximized,
                    "active": win.isActive,
                })

        return {
            "success": True,
            "count": len(windows),
            "windows": windows,
        }

    def focus_window(self, title: str) -> dict:
        """Bring a window to the front by title."""
        if not self._available:
            return {"success": False, "error": "pygetwindow not available"}

        win = self._find_window(title)
        if not win:
            return {"success": False, "error": f"No window found matching '{title}'"}

        try:
            if win.isMinimized:
                win.restore()
            win.activate()
            return {"success": True, "action": "focus", "window": win.title}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def minimize_window(self, title: str) -> dict:
        """Minimize a window."""
        if not self._available:
            return {"success": False, "error": "pygetwindow not available"}

        win = self._find_window(title)
        if not win:
            return {"success": False, "error": f"No window found matching '{title}'"}

        try:
            win.minimize()
            return {"success": True, "action": "minimize", "window": win.title}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def maximize_window(self, title: str) -> dict:
        """Maximize a window."""
        if not self._available:
            return {"success": False, "error": "pygetwindow not available"}

        win = self._find_window(title)
        if not win:
            return {"success": False, "error": f"No window found matching '{title}'"}

        try:
            win.maximize()
            return {"success": True, "action": "maximize", "window": win.title}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def restore_window(self, title: str) -> dict:
        """Restore a minimized/maximized window."""
        if not self._available:
            return {"success": False, "error": "pygetwindow not available"}

        win = self._find_window(title)
        if not win:
            return {"success": False, "error": f"No window found matching '{title}'"}

        try:
            win.restore()
            return {"success": True, "action": "restore", "window": win.title}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def close_window(self, title: str) -> dict:
        """Close a window."""
        if not self._available:
            return {"success": False, "error": "pygetwindow not available"}

        win = self._find_window(title)
        if not win:
            return {"success": False, "error": f"No window found matching '{title}'"}

        try:
            win.close()
            return {"success": True, "action": "close", "window": win.title}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def resize_window(self, title: str, width: int, height: int) -> dict:
        """Resize a window."""
        if not self._available:
            return {"success": False, "error": "pygetwindow not available"}

        win = self._find_window(title)
        if not win:
            return {"success": False, "error": f"No window found matching '{title}'"}

        try:
            win.resizeTo(width, height)
            return {"success": True, "action": "resize", "window": win.title,
                    "width": width, "height": height}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def move_window(self, title: str, x: int, y: int) -> dict:
        """Move a window to coordinates."""
        if not self._available:
            return {"success": False, "error": "pygetwindow not available"}

        win = self._find_window(title)
        if not win:
            return {"success": False, "error": f"No window found matching '{title}'"}

        try:
            win.moveTo(x, y)
            return {"success": True, "action": "move", "window": win.title,
                    "x": x, "y": y}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_active_window(self) -> dict:
        """Get the currently active window."""
        if not self._available:
            return {"success": False, "error": "pygetwindow not available"}

        try:
            win = self._gw.getActiveWindow()
            if win:
                return {
                    "success": True,
                    "title": win.title,
                    "size": (win.width, win.height),
                    "position": (win.left, win.top),
                }
            return {"success": True, "title": None}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_status(self) -> dict:
        """Return window manager status."""
        return {
            "available": self._available,
            "active_window": self.get_active_window().get("title", "unknown"),
        }
