"""
Phase 8 Desktop Automation — Unit Tests.

Tests for:
  - AppLauncher (registry, name resolution, launch)
  - WindowManager (listing, fuzzy match)
  - FileOperations (list, search, safety, organize)
  - SystemMonitor (CPU, RAM, disk, battery, system info)
  - ClipboardManager (get/set/history)
  - EmailAgent (config, status)
  - DesktopAutomation (status, bounds checking)
  - ScreenCapture (status)
  - VoiceCommander desktop intents (30+ new patterns)
"""

import os
import sys
import tempfile
import shutil

import pytest

# ─── AppLauncher Tests ──────────────────────────────────────────

class TestAppLauncher:
    """Test application launching and registry."""

    def test_default_registry_populated(self):
        from app.desktop.launcher import AppLauncher
        launcher = AppLauncher()
        apps = launcher.list_apps()
        assert len(apps) > 10, "Should have 10+ built-in apps"

    def test_resolve_by_name(self):
        from app.desktop.launcher import AppLauncher
        launcher = AppLauncher()
        entry = launcher._resolve_app("notepad")
        assert entry is not None
        assert any("notepad" in p.lower() for p in entry.get("paths", []))

    def test_resolve_by_alias(self):
        from app.desktop.launcher import AppLauncher
        launcher = AppLauncher()
        entry = launcher._resolve_app("file explorer")
        assert entry is not None

    def test_resolve_unknown_returns_none(self):
        from app.desktop.launcher import AppLauncher
        launcher = AppLauncher()
        entry = launcher._resolve_app("nonexistent_app_xyz")
        assert entry is None

    def test_launch_unknown_app_fails(self):
        from app.desktop.launcher import AppLauncher
        launcher = AppLauncher()
        result = launcher.launch("nonexistent_app_xyz_12345")
        assert result["success"] is False
        assert "error" in result

    def test_register_custom_app(self):
        from app.desktop.launcher import AppLauncher
        launcher = AppLauncher()
        result = launcher.register_app("myapp", r"C:\fake\myapp.exe")
        assert result["success"] is True
        assert launcher._resolve_app("myapp") is not None

    def test_get_available_apps(self):
        from app.desktop.launcher import AppLauncher
        launcher = AppLauncher()
        available = launcher.get_available_apps()
        assert isinstance(available, list)

    def test_get_status(self):
        from app.desktop.launcher import AppLauncher
        launcher = AppLauncher()
        status = launcher.get_status()
        assert "total_registered" in status
        assert "available" in status


# ─── WindowManager Tests ───────────────────────────────────────

class TestWindowManager:
    """Test window management."""

    def test_init_available(self):
        from app.desktop.windows import WindowManager
        wm = WindowManager()
        # May or may not be available depending on env
        assert isinstance(wm.available, bool)

    def test_list_windows_returns_dict(self):
        from app.desktop.windows import WindowManager
        wm = WindowManager()
        result = wm.list_windows()
        assert isinstance(result, dict)
        assert "windows" in result

    def test_focus_missing_window(self):
        from app.desktop.windows import WindowManager
        wm = WindowManager()
        result = wm.focus_window("nonexistent_window_xyz_99999")
        assert result["success"] is False

    def test_get_status(self):
        from app.desktop.windows import WindowManager
        wm = WindowManager()
        status = wm.get_status()
        assert "available" in status


# ─── FileOperations Tests ──────────────────────────────────────

class TestFileOperations:
    """Test file system operations with safety checks."""

    def test_list_dir_current(self):
        from app.desktop.file_ops import FileOperations
        fo = FileOperations(allowed_dirs=[os.path.expanduser("~")])
        result = fo.list_dir(os.path.expanduser("~"))
        assert result["success"] is True
        assert result["count"] > 0

    def test_list_dir_blocked_path(self):
        from app.desktop.file_ops import FileOperations
        fo = FileOperations(allowed_dirs=[r"C:\Users\test"])
        result = fo.list_dir(r"C:\Windows\System32")
        assert result["success"] is False
        assert "outside" in result.get("error", "").lower() or "allowed" in result.get("error", "").lower()

    def test_search_files(self):
        from app.desktop.file_ops import FileOperations
        # Search in the project directory
        project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        fo = FileOperations(allowed_dirs=[project_dir])
        result = fo.search_files("*.py", project_dir)
        assert result["success"] is True
        assert result["count"] > 0

    def test_get_file_info(self):
        from app.desktop.file_ops import FileOperations
        project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        fo = FileOperations(allowed_dirs=[project_dir])
        result = fo.get_file_info(os.path.join(project_dir, "requirements.txt"))
        assert result["success"] is True
        assert "size" in result

    def test_organize_by_type(self):
        from app.desktop.file_ops import FileOperations
        # Create temp dir with test files
        tmpdir = tempfile.mkdtemp()
        try:
            fo = FileOperations(allowed_dirs=[tmpdir])
            # Create test files
            for name in ["test.py", "test.jpg", "test.pdf", "test.mp3"]:
                with open(os.path.join(tmpdir, name), "w") as f:
                    f.write("test")
            result = fo.organize_by_type(tmpdir)
            assert result["success"] is True
            assert result["total_moved"] == 4
        finally:
            shutil.rmtree(tmpdir)

    def test_human_size(self):
        from app.desktop.file_ops import FileOperations
        assert "KB" in FileOperations._human_size(1500)
        assert "MB" in FileOperations._human_size(1500000)
        assert "B" in FileOperations._human_size(500)

    def test_delete_blocked_for_dirs(self):
        from app.desktop.file_ops import FileOperations
        tmpdir = tempfile.mkdtemp()
        try:
            fo = FileOperations(allowed_dirs=[tmpdir])
            result = fo.delete_file(tmpdir)
            assert result["success"] is False
        finally:
            shutil.rmtree(tmpdir)


# ─── SystemMonitor Tests ──────────────────────────────────────

class TestSystemMonitor:
    """Test system resource monitoring."""

    def test_system_info(self):
        from app.desktop.system_info import SystemMonitor
        mon = SystemMonitor()
        info = mon.get_system_info()
        assert info["success"] is True
        assert "os" in info
        assert "python_version" in info

    def test_cpu_usage(self):
        from app.desktop.system_info import SystemMonitor
        mon = SystemMonitor()
        if not mon.available:
            pytest.skip("psutil not installed")
        result = mon.get_cpu_usage(interval=0.1)
        assert result["success"] is True
        assert "percent" in result

    def test_memory_usage(self):
        from app.desktop.system_info import SystemMonitor
        mon = SystemMonitor()
        if not mon.available:
            pytest.skip("psutil not installed")
        result = mon.get_memory_usage()
        assert result["success"] is True
        assert result["total_gb"] > 0

    def test_disk_usage(self):
        from app.desktop.system_info import SystemMonitor
        mon = SystemMonitor()
        if not mon.available:
            pytest.skip("psutil not installed")
        result = mon.get_disk_usage()
        assert result["success"] is True
        assert result["total_gb"] > 0

    def test_battery(self):
        from app.desktop.system_info import SystemMonitor
        mon = SystemMonitor()
        if not mon.available:
            pytest.skip("psutil not installed")
        result = mon.get_battery()
        assert result["success"] is True

    def test_full_report(self):
        from app.desktop.system_info import SystemMonitor
        mon = SystemMonitor()
        if not mon.available:
            pytest.skip("psutil not installed")
        report = mon.get_full_report()
        assert report["success"] is True
        assert "cpu" in report
        assert "memory" in report


# ─── ClipboardManager Tests ───────────────────────────────────

class TestClipboardManager:
    """Test clipboard management."""

    def test_init(self):
        from app.desktop.clipboard import ClipboardManager
        cm = ClipboardManager()
        assert isinstance(cm.available, bool)

    def test_get_history_empty(self):
        from app.desktop.clipboard import ClipboardManager
        cm = ClipboardManager()
        history = cm.get_history()
        assert history["success"] is True
        assert isinstance(history["entries"], list)

    def test_status(self):
        from app.desktop.clipboard import ClipboardManager
        cm = ClipboardManager()
        status = cm.get_status()
        assert "available" in status
        assert "history_size" in status


# ─── EmailAgent Tests ─────────────────────────────────────────

class TestEmailAgent:
    """Test email agent configuration."""

    def test_not_configured_by_default(self):
        from app.desktop.email_agent import EmailAgent
        agent = EmailAgent()
        assert agent.configured is False

    def test_configured_with_creds(self):
        from app.desktop.email_agent import EmailAgent
        agent = EmailAgent(email_address="test@test.com", password="pass123")
        assert agent.configured is True

    def test_get_status(self):
        from app.desktop.email_agent import EmailAgent
        agent = EmailAgent()
        status = agent.get_status()
        assert "configured" in status
        assert "connected" in status


# ─── DesktopAutomation Tests ──────────────────────────────────

class TestDesktopAutomation:
    """Test mouse/keyboard automation."""

    def test_init(self):
        from app.desktop.automation import DesktopAutomation
        da = DesktopAutomation()
        assert isinstance(da.available, bool)

    def test_get_status(self):
        from app.desktop.automation import DesktopAutomation
        da = DesktopAutomation()
        status = da.get_status()
        assert "available" in status
        assert "safe_mode" in status

    def test_bounds_check(self):
        from app.desktop.automation import DesktopAutomation
        da = DesktopAutomation()
        # Negative coords should fail
        assert da._check_bounds(-1, -1) is False
        assert da._check_bounds(100, 100) is True  # Assuming normal screen

    def test_action_log_empty(self):
        from app.desktop.automation import DesktopAutomation
        da = DesktopAutomation()
        log = da.get_action_log()
        assert isinstance(log, list)
        assert len(log) == 0


# ─── ScreenCapture Tests ─────────────────────────────────────

class TestScreenCapture:
    """Test screenshot capture."""

    def test_init(self):
        from app.desktop.screenshot import ScreenCapture
        sc = ScreenCapture()
        assert isinstance(sc.available, bool)

    def test_get_status(self):
        from app.desktop.screenshot import ScreenCapture
        sc = ScreenCapture()
        status = sc.get_status()
        assert "available" in status
        assert "save_dir" in status


# ─── VoiceCommander Desktop Intent Tests ─────────────────────

class TestDesktopIntentParsing:
    """Test the 30+ new desktop intent patterns."""

    def _make_commander(self):
        from app.voice.commander import VoiceCommander
        return VoiceCommander(context={})

    def test_launch_app_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("open chrome")
        assert intent.intent == "launch_app"
        assert intent.action == "desktop.launch"
        assert "chrome" in intent.query.lower()

    def test_launch_start_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("launch notepad")
        assert intent.intent == "launch_app"

    def test_screenshot_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("screenshot")
        assert intent.intent == "screenshot"
        assert intent.action == "desktop.screenshot"

    def test_battery_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("battery")
        assert intent.intent == "battery"
        assert intent.action == "desktop.battery"

    def test_cpu_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("cpu")
        assert intent.intent == "cpu"
        assert intent.action == "desktop.cpu"

    def test_system_info_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("system info")
        assert intent.intent == "system_info"
        assert intent.action == "desktop.system"

    def test_list_files_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("list files C:\\Users")
        assert intent.intent == "list_files"
        assert intent.action == "desktop.files"

    def test_check_email_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("check email")
        assert intent.intent == "check_email"
        assert intent.action == "desktop.email"

    def test_clipboard_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("clipboard")
        assert intent.intent == "clipboard"
        assert intent.action == "desktop.clipboard"

    def test_processes_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("processes")
        assert intent.intent == "processes"
        assert intent.action == "desktop.processes"

    def test_windows_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("list windows")
        assert intent.intent == "list_windows"
        assert intent.action == "desktop.windows"

    def test_focus_window_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("focus chrome")
        assert intent.intent == "focus_window"
        assert intent.action == "desktop.focus"

    def test_close_app_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("kill app notepad")
        assert intent.intent == "close_app"
        assert intent.action == "desktop.close"

    def test_disk_intent(self):
        c = self._make_commander()
        intent = c.parse_intent("disk space")
        assert intent.intent == "disk"
        assert intent.action == "desktop.disk"
