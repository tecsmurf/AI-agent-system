"""
Desktop Automation — Phase 8 package.

Provides system-level control capabilities:
  - Mouse/keyboard automation (pyautogui)
  - Window management (pygetwindow)
  - Application launching (subprocess)
  - Email management (IMAP/SMTP)
  - File operations (pathlib/shutil)
  - Screenshot capture (pyautogui + Pillow)
  - System monitoring (psutil)
  - Clipboard management (pyperclip)
"""

from app.desktop.launcher import AppLauncher
from app.desktop.file_ops import FileOperations
from app.desktop.system_info import SystemMonitor
from app.desktop.clipboard import ClipboardManager

__all__ = [
    "AppLauncher",
    "FileOperations",
    "SystemMonitor",
    "ClipboardManager",
]
