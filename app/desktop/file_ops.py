"""
FileOperations — Safe file system operations.

Provides:
  - List directory contents with metadata
  - Search files by pattern (glob)
  - Move, copy, delete files
  - Create directories
  - Read text files
  - Organize files by type (auto-sort by extension)
  - Path safety: refuses operations outside allowed directories
"""

from __future__ import annotations

import glob
import logging
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger("agent.desktop.file_ops")


# File type categories for auto-organization
FILE_CATEGORIES = {
    "images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico", ".tiff"},
    "documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"},
    "videos": {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"},
    "audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a"},
    "archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"},
    "code": {".py", ".js", ".ts", ".java", ".cpp", ".c", ".h", ".html", ".css", ".json", ".xml", ".yaml", ".yml", ".md"},
    "executables": {".exe", ".msi", ".bat", ".cmd", ".ps1", ".sh"},
    "data": {".db", ".sql", ".sqlite", ".json", ".xml", ".csv", ".parquet"},
}


class FileOperations:
    """
    Safe file system operations with path restriction.

    All operations are restricted to allowed directories
    to prevent accidental system file modification.
    """

    def __init__(self, allowed_dirs: Optional[list[str]] = None):
        if allowed_dirs:
            self._allowed = [os.path.abspath(d) for d in allowed_dirs]
        else:
            self._allowed = [os.path.expanduser("~")]

    def _is_allowed(self, path: str) -> bool:
        """Check if a path is within allowed directories."""
        abs_path = os.path.abspath(path)
        return any(abs_path.startswith(d) for d in self._allowed)

    def _check_path(self, path: str) -> Optional[dict]:
        """Validate a path. Returns error dict if invalid, None if OK."""
        if not self._is_allowed(path):
            return {
                "success": False,
                "error": f"Path '{path}' is outside allowed directories. "
                         f"Allowed: {self._allowed}",
            }
        return None

    def list_dir(self, path: str = ".") -> dict:
        """
        List directory contents with metadata.

        Returns files and subdirectories with size, type, and modification time.
        """
        check = self._check_path(path)
        if check:
            return check

        abs_path = os.path.abspath(path)
        if not os.path.isdir(abs_path):
            return {"success": False, "error": f"Not a directory: {abs_path}"}

        try:
            entries = []
            for name in sorted(os.listdir(abs_path)):
                full = os.path.join(abs_path, name)
                try:
                    stat = os.stat(full)
                    entries.append({
                        "name": name,
                        "type": "directory" if os.path.isdir(full) else "file",
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        "extension": Path(name).suffix.lower() if os.path.isfile(full) else "",
                    })
                except (PermissionError, OSError):
                    entries.append({"name": name, "type": "unknown", "error": "permission denied"})

            return {
                "success": True,
                "path": abs_path,
                "count": len(entries),
                "entries": entries,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def search_files(self, pattern: str, root: str = ".") -> dict:
        """
        Search for files matching a glob pattern recursively.

        Examples: "*.py", "**/*.json", "report*"
        """
        check = self._check_path(root)
        if check:
            return check

        abs_root = os.path.abspath(root)
        try:
            matches = []
            for path in glob.glob(os.path.join(abs_root, "**", pattern), recursive=True):
                try:
                    stat = os.stat(path)
                    matches.append({
                        "path": path,
                        "name": os.path.basename(path),
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    })
                except OSError:
                    continue

            return {
                "success": True,
                "pattern": pattern,
                "root": abs_root,
                "count": len(matches),
                "matches": matches[:100],  # Cap at 100 results
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_file_info(self, path: str) -> dict:
        """Get detailed info about a file."""
        check = self._check_path(path)
        if check:
            return check

        abs_path = os.path.abspath(path)
        if not os.path.exists(abs_path):
            return {"success": False, "error": f"File not found: {abs_path}"}

        try:
            stat = os.stat(abs_path)
            p = Path(abs_path)
            return {
                "success": True,
                "path": abs_path,
                "name": p.name,
                "extension": p.suffix,
                "size": stat.st_size,
                "size_human": self._human_size(stat.st_size),
                "type": "directory" if p.is_dir() else "file",
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                "parent": str(p.parent),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def read_file(self, path: str, max_bytes: int = 10000) -> dict:
        """Read text file contents (truncated to max_bytes)."""
        check = self._check_path(path)
        if check:
            return check

        abs_path = os.path.abspath(path)
        if not os.path.isfile(abs_path):
            return {"success": False, "error": f"Not a file: {abs_path}"}

        try:
            size = os.path.getsize(abs_path)
            with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read(max_bytes)
            truncated = size > max_bytes
            return {
                "success": True,
                "path": abs_path,
                "content": content,
                "size": size,
                "truncated": truncated,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def move_file(self, src: str, dst: str) -> dict:
        """Move a file or directory."""
        for p in [src, dst]:
            check = self._check_path(p)
            if check:
                return check

        try:
            shutil.move(src, dst)
            logger.info(f"Moved {src} → {dst}")
            return {"success": True, "action": "move", "from": src, "to": dst}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def copy_file(self, src: str, dst: str) -> dict:
        """Copy a file or directory."""
        for p in [src, dst]:
            check = self._check_path(p)
            if check:
                return check

        try:
            if os.path.isdir(src):
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
            logger.info(f"Copied {src} → {dst}")
            return {"success": True, "action": "copy", "from": src, "to": dst}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def delete_file(self, path: str) -> dict:
        """Delete a file (NOT directories for safety)."""
        check = self._check_path(path)
        if check:
            return check

        abs_path = os.path.abspath(path)
        if not os.path.isfile(abs_path):
            return {"success": False, "error": f"Not a file (won't delete dirs): {abs_path}"}

        try:
            os.remove(abs_path)
            logger.info(f"Deleted {abs_path}")
            return {"success": True, "action": "delete", "path": abs_path}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_dir(self, path: str) -> dict:
        """Create a directory (with parents)."""
        check = self._check_path(path)
        if check:
            return check

        try:
            os.makedirs(path, exist_ok=True)
            return {"success": True, "action": "create_dir", "path": os.path.abspath(path)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def organize_by_type(self, directory: str) -> dict:
        """
        Auto-organize files in a directory by extension type.

        Creates subdirectories (images/, documents/, videos/, etc.)
        and moves files into them based on extension.
        """
        check = self._check_path(directory)
        if check:
            return check

        abs_dir = os.path.abspath(directory)
        if not os.path.isdir(abs_dir):
            return {"success": False, "error": f"Not a directory: {abs_dir}"}

        moved = {}
        errors = []

        for name in os.listdir(abs_dir):
            full = os.path.join(abs_dir, name)
            if not os.path.isfile(full):
                continue

            ext = Path(name).suffix.lower()
            category = "other"
            for cat, exts in FILE_CATEGORIES.items():
                if ext in exts:
                    category = cat
                    break

            target_dir = os.path.join(abs_dir, category)
            os.makedirs(target_dir, exist_ok=True)

            try:
                dest = os.path.join(target_dir, name)
                if not os.path.exists(dest):
                    shutil.move(full, dest)
                    moved.setdefault(category, []).append(name)
            except Exception as e:
                errors.append({"file": name, "error": str(e)})

        total = sum(len(v) for v in moved.values())
        return {
            "success": True,
            "directory": abs_dir,
            "total_moved": total,
            "categories": {k: len(v) for k, v in moved.items()},
            "errors": errors[:10],
        }

    @staticmethod
    def _human_size(size_bytes: int) -> str:
        """Convert bytes to human-readable string."""
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if abs(size_bytes) < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"

    def get_status(self) -> dict:
        """Return file ops status."""
        return {
            "allowed_dirs": self._allowed,
        }
