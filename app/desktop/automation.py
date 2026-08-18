"""
DesktopAutomation — Mouse and keyboard control via pyautogui.

Provides safe, bounded access to:
  - Mouse: click, double-click, right-click, move, drag, scroll
  - Keyboard: type text, hotkeys, press/release keys
  - Safety: FAILSAFE enabled, bounds checking, action logging
"""

from __future__ import annotations

import logging
import time
from typing import Optional, Tuple

logger = logging.getLogger("agent.desktop.automation")


class DesktopAutomation:
    """
    Mouse and keyboard controller using pyautogui.

    Safety:
    - pyautogui.FAILSAFE = True (move mouse to top-left to abort)
    - All coordinates are bounds-checked before execution
    - All actions are logged for auditing
    """

    def __init__(self, safe_mode: bool = True, action_delay: float = 0.1):
        try:
            import pyautogui
            self._pag = pyautogui
            self._pag.FAILSAFE = True
            self._pag.PAUSE = action_delay
            self._available = True
        except ImportError:
            self._pag = None
            self._available = False
            logger.warning("pyautogui not installed — desktop automation unavailable")

        self._safe_mode = safe_mode
        self._action_log: list[dict] = []

    @property
    def available(self) -> bool:
        return self._available

    def get_screen_size(self) -> Tuple[int, int]:
        """Get screen resolution."""
        if not self._available:
            return (1920, 1080)
        return self._pag.size()

    def _check_bounds(self, x: int, y: int) -> bool:
        """Verify coordinates are within screen bounds."""
        w, h = self.get_screen_size()
        return 0 <= x < w and 0 <= y < h

    def _log_action(self, action: str, **kwargs):
        """Log an automation action."""
        entry = {"action": action, "time": time.time(), **kwargs}
        self._action_log.append(entry)
        logger.info(f"Desktop action: {action} {kwargs}")

    # ─── Mouse ────────────────────────────────────────────────

    def click(self, x: Optional[int] = None, y: Optional[int] = None) -> dict:
        """Click at coordinates (or current position if None)."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        if x is not None and y is not None:
            if not self._check_bounds(x, y):
                return {"success": False, "error": f"Coordinates ({x},{y}) out of bounds"}
            self._pag.click(x, y)
        else:
            self._pag.click()
        self._log_action("click", x=x, y=y)
        return {"success": True, "action": "click", "x": x, "y": y}

    def double_click(self, x: Optional[int] = None, y: Optional[int] = None) -> dict:
        """Double-click at coordinates."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        if x is not None and y is not None:
            if not self._check_bounds(x, y):
                return {"success": False, "error": f"Coordinates ({x},{y}) out of bounds"}
            self._pag.doubleClick(x, y)
        else:
            self._pag.doubleClick()
        self._log_action("double_click", x=x, y=y)
        return {"success": True, "action": "double_click", "x": x, "y": y}

    def right_click(self, x: Optional[int] = None, y: Optional[int] = None) -> dict:
        """Right-click at coordinates."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        if x is not None and y is not None:
            if not self._check_bounds(x, y):
                return {"success": False, "error": f"Coordinates ({x},{y}) out of bounds"}
            self._pag.rightClick(x, y)
        else:
            self._pag.rightClick()
        self._log_action("right_click", x=x, y=y)
        return {"success": True, "action": "right_click", "x": x, "y": y}

    def move_to(self, x: int, y: int, duration: float = 0.3) -> dict:
        """Move mouse to coordinates."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        if not self._check_bounds(x, y):
            return {"success": False, "error": f"Coordinates ({x},{y}) out of bounds"}
        self._pag.moveTo(x, y, duration=duration)
        self._log_action("move_to", x=x, y=y)
        return {"success": True, "action": "move_to", "x": x, "y": y}

    def drag_to(self, x: int, y: int, duration: float = 0.5) -> dict:
        """Drag from current position to target."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        if not self._check_bounds(x, y):
            return {"success": False, "error": f"Coordinates ({x},{y}) out of bounds"}
        self._pag.dragTo(x, y, duration=duration)
        self._log_action("drag_to", x=x, y=y)
        return {"success": True, "action": "drag_to", "x": x, "y": y}

    def scroll(self, clicks: int = 3, direction: str = "down") -> dict:
        """Scroll up or down."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        amount = -clicks if direction == "down" else clicks
        self._pag.scroll(amount)
        self._log_action("scroll", clicks=clicks, direction=direction)
        return {"success": True, "action": "scroll", "direction": direction}

    def get_mouse_position(self) -> Tuple[int, int]:
        """Get current mouse position."""
        if not self._available:
            return (0, 0)
        return self._pag.position()

    # ─── Keyboard ─────────────────────────────────────────────

    def type_text(self, text: str, interval: float = 0.02) -> dict:
        """Type text character by character."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        self._pag.typewrite(text, interval=interval)
        self._log_action("type_text", length=len(text))
        return {"success": True, "action": "type_text", "length": len(text)}

    def hotkey(self, *keys: str) -> dict:
        """Press a keyboard shortcut (e.g., hotkey('ctrl', 'c'))."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        self._pag.hotkey(*keys)
        self._log_action("hotkey", keys=list(keys))
        return {"success": True, "action": "hotkey", "keys": list(keys)}

    def press_key(self, key: str) -> dict:
        """Press and release a single key."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        self._pag.press(key)
        self._log_action("press_key", key=key)
        return {"success": True, "action": "press_key", "key": key}

    def key_down(self, key: str) -> dict:
        """Hold a key down."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        self._pag.keyDown(key)
        self._log_action("key_down", key=key)
        return {"success": True, "action": "key_down", "key": key}

    def key_up(self, key: str) -> dict:
        """Release a key."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}
        self._pag.keyUp(key)
        self._log_action("key_up", key=key)
        return {"success": True, "action": "key_up", "key": key}

    # ─── Status ───────────────────────────────────────────────

    def get_action_log(self, last_n: int = 20) -> list[dict]:
        """Return recent actions."""
        return self._action_log[-last_n:]

    def get_status(self) -> dict:
        """Return automation status."""
        return {
            "available": self._available,
            "safe_mode": self._safe_mode,
            "screen_size": self.get_screen_size(),
            "total_actions": len(self._action_log),
        }
