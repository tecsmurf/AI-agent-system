"""
ScreenCapture — Screenshot and screen analysis.

Provides:
  - Full-screen screenshot
  - Region screenshot
  - Window-specific screenshot
  - Pixel color at coordinates
  - LLM-powered screen description
"""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime
from typing import Optional, Tuple

logger = logging.getLogger("agent.desktop.screenshot")


class ScreenCapture:
    """
    Screenshot capture and analysis.

    Uses pyautogui for screenshots and optionally sends
    to the LLM for description/analysis.
    """

    def __init__(self, save_dir: Optional[str] = None):
        self._save_dir = save_dir or os.path.join(
            os.path.expanduser("~"), "Pictures", "AgentScreenshots"
        )
        os.makedirs(self._save_dir, exist_ok=True)

        try:
            import pyautogui
            self._pag = pyautogui
            self._available = True
        except ImportError:
            self._pag = None
            self._available = False
            logger.warning("pyautogui not installed — screenshots unavailable")

    @property
    def available(self) -> bool:
        return self._available

    def _generate_filename(self, prefix: str = "screenshot") -> str:
        """Generate a timestamped filename."""
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self._save_dir, f"{prefix}_{ts}.png")

    def capture_full(self) -> dict:
        """Take a full-screen screenshot."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}

        try:
            filepath = self._generate_filename("full")
            screenshot = self._pag.screenshot()
            screenshot.save(filepath)
            size = os.path.getsize(filepath)
            logger.info(f"Screenshot saved: {filepath}")
            return {
                "success": True,
                "path": filepath,
                "size": size,
                "resolution": screenshot.size,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def capture_region(self, x: int, y: int, width: int, height: int) -> dict:
        """Take a screenshot of a specific region."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}

        try:
            filepath = self._generate_filename("region")
            screenshot = self._pag.screenshot(region=(x, y, width, height))
            screenshot.save(filepath)
            logger.info(f"Region screenshot saved: {filepath}")
            return {
                "success": True,
                "path": filepath,
                "region": {"x": x, "y": y, "width": width, "height": height},
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def capture_window(self, title: str) -> dict:
        """Capture a specific window by title."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}

        try:
            import pygetwindow as gw
        except ImportError:
            return {"success": False, "error": "pygetwindow not available"}

        try:
            # Find the window
            windows = gw.getWindowsWithTitle(title)
            if not windows:
                # Fuzzy match
                for win in gw.getAllWindows():
                    if title.lower() in win.title.lower():
                        windows = [win]
                        break

            if not windows:
                return {"success": False, "error": f"No window found: '{title}'"}

            win = windows[0]
            # Capture the window region
            region = (win.left, win.top, win.width, win.height)
            filepath = self._generate_filename(f"window_{title[:20].replace(' ', '_')}")
            screenshot = self._pag.screenshot(region=region)
            screenshot.save(filepath)
            return {
                "success": True,
                "path": filepath,
                "window": win.title,
                "region": {"x": win.left, "y": win.top, "w": win.width, "h": win.height},
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_pixel_color(self, x: int, y: int) -> dict:
        """Get the color of a pixel at coordinates."""
        if not self._available:
            return {"success": False, "error": "pyautogui not available"}

        try:
            r, g, b = self._pag.pixel(x, y)
            hex_color = f"#{r:02x}{g:02x}{b:02x}"
            return {
                "success": True,
                "x": x, "y": y,
                "rgb": (r, g, b),
                "hex": hex_color,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def describe_screen(self, provider=None) -> dict:
        """
        Take a screenshot and describe it using the LLM.

        This is a placeholder — actual vision model integration
        depends on the model provider supporting image input.
        """
        capture = self.capture_full()
        if not capture["success"]:
            return capture

        # For now, return the screenshot path and metadata
        # Full vision integration would send the image to a multimodal LLM
        return {
            "success": True,
            "screenshot": capture["path"],
            "resolution": capture.get("resolution"),
            "description": (
                "Screenshot captured. Vision-based description requires a "
                "multimodal model (GPT-4V, Gemini Vision, etc.)."
            ),
        }

    def get_recent_screenshots(self, count: int = 5) -> list[dict]:
        """List recent screenshots."""
        try:
            files = sorted(
                [
                    os.path.join(self._save_dir, f)
                    for f in os.listdir(self._save_dir)
                    if f.endswith(".png")
                ],
                key=os.path.getmtime,
                reverse=True,
            )[:count]
            return [
                {
                    "path": f,
                    "name": os.path.basename(f),
                    "size": os.path.getsize(f),
                    "time": datetime.fromtimestamp(os.path.getmtime(f)).isoformat(),
                }
                for f in files
            ]
        except Exception:
            return []

    def get_status(self) -> dict:
        """Return screenshot status."""
        return {
            "available": self._available,
            "save_dir": self._save_dir,
            "recent_count": len(self.get_recent_screenshots()),
        }
