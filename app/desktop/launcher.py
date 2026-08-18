"""
AppLauncher — Launch and manage desktop applications.

Provides:
  - Launch apps by common name (Chrome, VS Code, Notepad, etc.)
  - Launch by executable path
  - Kill running applications
  - Custom app registration
  - Built-in Windows app registry
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

logger = logging.getLogger("agent.desktop.launcher")


# ─── Built-in App Registry (Windows) ────────────────────────────

DEFAULT_APP_REGISTRY = {
    # Browsers
    "chrome": {
        "paths": [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ],
        "aliases": ["google chrome", "browser"],
    },
    "firefox": {
        "paths": [
            r"C:\Program Files\Mozilla Firefox\firefox.exe",
            r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
        ],
        "aliases": ["mozilla firefox"],
    },
    "edge": {
        "paths": [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ],
        "aliases": ["microsoft edge"],
    },

    # Editors
    "vscode": {
        "paths": [
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
            r"C:\Program Files\Microsoft VS Code\Code.exe",
        ],
        "aliases": ["vs code", "visual studio code", "code"],
    },
    "notepad": {
        "paths": [r"C:\Windows\System32\notepad.exe"],
        "aliases": ["text editor"],
    },
    "notepad++": {
        "paths": [
            r"C:\Program Files\Notepad++\notepad++.exe",
            r"C:\Program Files (x86)\Notepad++\notepad++.exe",
        ],
        "aliases": ["npp"],
    },

    # System tools
    "explorer": {
        "paths": [r"C:\Windows\explorer.exe"],
        "aliases": ["file explorer", "files", "file manager"],
    },
    "terminal": {
        "paths": [
            os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe"),
            r"C:\Windows\System32\cmd.exe",
        ],
        "aliases": ["cmd", "command prompt", "powershell", "windows terminal"],
    },
    "calculator": {
        "paths": ["calc.exe"],
        "aliases": ["calc"],
    },
    "task_manager": {
        "paths": [r"C:\Windows\System32\Taskmgr.exe"],
        "aliases": ["task manager", "taskmgr"],
    },
    "settings": {
        "paths": ["ms-settings:"],
        "aliases": ["windows settings", "system settings"],
        "use_start": True,
    },
    "control_panel": {
        "paths": ["control"],
        "aliases": ["control panel"],
    },

    # Communication
    "discord": {
        "paths": [
            os.path.expandvars(r"%LOCALAPPDATA%\Discord\Update.exe --processStart Discord.exe"),
        ],
        "aliases": [],
    },
    "telegram": {
        "paths": [
            os.path.expandvars(r"%APPDATA%\Telegram Desktop\Telegram.exe"),
        ],
        "aliases": ["telegram desktop"],
    },
    "whatsapp": {
        "paths": [
            os.path.expandvars(r"%LOCALAPPDATA%\WhatsApp\WhatsApp.exe"),
        ],
        "aliases": [],
    },

    # Media
    "spotify": {
        "paths": [
            os.path.expandvars(r"%APPDATA%\Spotify\Spotify.exe"),
        ],
        "aliases": ["music"],
    },
    "vlc": {
        "paths": [
            r"C:\Program Files\VideoLAN\VLC\vlc.exe",
            r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe",
        ],
        "aliases": ["vlc player", "video player"],
    },
}


class AppLauncher:
    """
    Launch and manage desktop applications.

    Uses a built-in registry of common Windows apps with
    path auto-detection and fuzzy name matching.
    Supports custom app registration persisted to JSON.
    """

    def __init__(self, registry_file: Optional[str] = None):
        self._registry = dict(DEFAULT_APP_REGISTRY)
        self._registry_file = registry_file
        self._running: dict[str, subprocess.Popen] = {}

        # Load custom apps
        if registry_file and os.path.exists(registry_file):
            self._load_custom_registry(registry_file)

    def _load_custom_registry(self, path: str):
        """Load custom app registrations from JSON."""
        try:
            with open(path, "r") as f:
                custom = json.load(f)
            self._registry.update(custom)
            logger.info(f"Loaded {len(custom)} custom app registrations")
        except Exception as e:
            logger.warning(f"Failed to load custom registry: {e}")

    def _save_custom_registry(self):
        """Save custom app registrations."""
        if not self._registry_file:
            return
        # Only save entries not in the default
        custom = {
            k: v for k, v in self._registry.items()
            if k not in DEFAULT_APP_REGISTRY
        }
        try:
            os.makedirs(os.path.dirname(self._registry_file), exist_ok=True)
            with open(self._registry_file, "w") as f:
                json.dump(custom, f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save custom registry: {e}")

    def _resolve_app(self, name: str) -> Optional[dict]:
        """Resolve an app name to its registry entry."""
        name_lower = name.strip().lower()

        # Direct match
        if name_lower in self._registry:
            return self._registry[name_lower]

        # Alias match
        for app_name, entry in self._registry.items():
            if name_lower in [a.lower() for a in entry.get("aliases", [])]:
                return entry

        # Fuzzy match (partial)
        for app_name, entry in self._registry.items():
            if name_lower in app_name.lower() or app_name.lower() in name_lower:
                return entry
            for alias in entry.get("aliases", []):
                if name_lower in alias.lower() or alias.lower() in name_lower:
                    return entry

        return None

    def _find_executable(self, entry: dict) -> Optional[str]:
        """Find the first existing executable path from an entry."""
        for path in entry.get("paths", []):
            expanded = os.path.expandvars(path)
            if os.path.exists(expanded) or not os.path.isabs(expanded):
                return expanded
        return None

    def launch(self, app_name: str, args: Optional[list[str]] = None) -> dict:
        """
        Launch an application by name.

        Args:
            app_name: Common name (e.g., "chrome", "notepad", "vscode")
            args: Optional arguments to pass to the app

        Returns:
            dict with success, app, pid
        """
        entry = self._resolve_app(app_name)
        if not entry:
            return {
                "success": False,
                "error": f"Unknown application: '{app_name}'. Use 'list apps' to see available apps.",
            }

        exe = self._find_executable(entry)
        if not exe:
            return {
                "success": False,
                "error": f"Application '{app_name}' not found at expected paths.",
            }

        try:
            if entry.get("use_start"):
                # Use 'start' for UWP/special apps
                os.startfile(exe)
                logger.info(f"Launched {app_name} via startfile")
                return {
                    "success": True,
                    "app": app_name,
                    "path": exe,
                    "method": "startfile",
                }
            else:
                cmd = [exe] + (args or [])
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW
                    if sys.platform == "win32" else 0,
                )
                self._running[app_name] = proc
                logger.info(f"Launched {app_name} (PID={proc.pid})")
                return {
                    "success": True,
                    "app": app_name,
                    "pid": proc.pid,
                    "path": exe,
                }
        except Exception as e:
            logger.error(f"Failed to launch {app_name}: {e}")
            return {"success": False, "error": str(e)}

    def launch_path(self, exe_path: str, args: Optional[list[str]] = None) -> dict:
        """Launch by explicit executable path."""
        if not os.path.exists(exe_path):
            return {"success": False, "error": f"File not found: {exe_path}"}

        try:
            cmd = [exe_path] + (args or [])
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            logger.info(f"Launched {exe_path} (PID={proc.pid})")
            return {"success": True, "path": exe_path, "pid": proc.pid}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def kill(self, app_name: str) -> dict:
        """Kill a running application by name."""
        try:
            import psutil
        except ImportError:
            return {"success": False, "error": "psutil not installed"}

        name_lower = app_name.strip().lower()
        killed = []

        for proc in psutil.process_iter(["name", "pid"]):
            try:
                pname = proc.info["name"].lower()
                if name_lower in pname or pname.replace(".exe", "") in name_lower:
                    proc.terminate()
                    killed.append({"name": proc.info["name"], "pid": proc.info["pid"]})
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if killed:
            logger.info(f"Killed {len(killed)} processes matching '{app_name}'")
            return {"success": True, "killed": killed}
        return {"success": False, "error": f"No running process found for '{app_name}'"}

    def register_app(self, name: str, path: str, aliases: Optional[list[str]] = None) -> dict:
        """Register a custom application."""
        self._registry[name.lower()] = {
            "paths": [path],
            "aliases": aliases or [],
        }
        self._save_custom_registry()
        return {"success": True, "registered": name, "path": path}

    def list_apps(self) -> list[dict]:
        """List all registered applications."""
        apps = []
        for name, entry in sorted(self._registry.items()):
            exe = self._find_executable(entry)
            apps.append({
                "name": name,
                "available": exe is not None,
                "path": exe,
                "aliases": entry.get("aliases", []),
            })
        return apps

    def get_available_apps(self) -> list[str]:
        """Return names of apps that are actually installed."""
        return [
            name for name, entry in self._registry.items()
            if self._find_executable(entry) is not None
        ]

    def get_status(self) -> dict:
        """Return launcher status."""
        available = self.get_available_apps()
        return {
            "total_registered": len(self._registry),
            "available": len(available),
            "running_tracked": len(self._running),
        }
