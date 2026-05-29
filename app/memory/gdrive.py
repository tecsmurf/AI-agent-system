"""
GoogleDriveSync — Cloud memory synchronization interface.

Provides an interface for syncing memory documents to Google Drive.
Includes a local filesystem fallback when Google Drive is not configured.
"""

from __future__ import annotations

import os
import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone

from app.config import MEMORY_DIR

logger = logging.getLogger("agent.memory.gdrive")

SYNC_DIR = os.path.join(MEMORY_DIR, "sync")
SYNC_LOG = os.path.join(SYNC_DIR, "sync_log.json")


class BaseCloudSync(ABC):
    """Abstract cloud sync interface."""

    @abstractmethod
    def upload(self, filepath: str, remote_path: str) -> bool: ...

    @abstractmethod
    def download(self, remote_path: str, local_path: str) -> bool: ...

    @abstractmethod
    def list_files(self, folder: str) -> list[str]: ...

    @abstractmethod
    def is_configured(self) -> bool: ...


class LocalSync(BaseCloudSync):
    """
    Local filesystem sync — mirrors files to a sync directory.

    Acts as a drop-in replacement when Google Drive is not configured.
    Useful for development and testing.
    """

    def __init__(self, sync_dir: str = SYNC_DIR):
        self.sync_dir = sync_dir
        os.makedirs(sync_dir, exist_ok=True)

    def upload(self, filepath: str, remote_path: str) -> bool:
        try:
            dest = os.path.join(self.sync_dir, remote_path)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(filepath, "r", encoding="utf-8") as src:
                content = src.read()
            with open(dest, "w", encoding="utf-8") as dst:
                dst.write(content)
            return True
        except Exception as e:
            logger.error(f"Local sync upload failed: {e}")
            return False

    def download(self, remote_path: str, local_path: str) -> bool:
        try:
            src = os.path.join(self.sync_dir, remote_path)
            if not os.path.exists(src):
                return False
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            with open(src, "r", encoding="utf-8") as f:
                content = f.read()
            with open(local_path, "w", encoding="utf-8") as f:
                f.write(content)
            return True
        except Exception as e:
            logger.error(f"Local sync download failed: {e}")
            return False

    def list_files(self, folder: str) -> list[str]:
        path = os.path.join(self.sync_dir, folder)
        if not os.path.exists(path):
            return []
        return [f for f in os.listdir(path) if os.path.isfile(os.path.join(path, f))]

    def is_configured(self) -> bool:
        return True  # Always available


class GoogleDriveSync(BaseCloudSync):
    """
    Google Drive sync via service account or OAuth.

    Requires: pip install google-api-python-client google-auth
    Environment: GOOGLE_DRIVE_CREDENTIALS_PATH, GOOGLE_DRIVE_FOLDER_ID
    """

    def __init__(self):
        self._creds_path = os.environ.get("GOOGLE_DRIVE_CREDENTIALS_PATH", "")
        self._folder_id = os.environ.get("GOOGLE_DRIVE_FOLDER_ID", "")
        self._service = None

    def _get_service(self):
        if self._service:
            return self._service
        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build

            creds = service_account.Credentials.from_service_account_file(
                self._creds_path,
                scopes=["https://www.googleapis.com/auth/drive.file"],
            )
            self._service = build("drive", "v3", credentials=creds)
            return self._service
        except Exception as e:
            logger.error(f"Google Drive auth failed: {e}")
            return None

    def upload(self, filepath: str, remote_path: str) -> bool:
        service = self._get_service()
        if not service:
            return False
        try:
            from googleapiclient.http import MediaFileUpload
            media = MediaFileUpload(filepath, mimetype="text/markdown")
            file_meta = {"name": os.path.basename(remote_path), "parents": [self._folder_id]}
            service.files().create(body=file_meta, media_body=media).execute()
            return True
        except Exception as e:
            logger.error(f"Google Drive upload failed: {e}")
            return False

    def download(self, remote_path: str, local_path: str) -> bool:
        logger.warning("Google Drive download not yet implemented")
        return False

    def list_files(self, folder: str) -> list[str]:
        service = self._get_service()
        if not service:
            return []
        try:
            results = service.files().list(
                q=f"'{self._folder_id}' in parents",
                fields="files(name)",
            ).execute()
            return [f["name"] for f in results.get("files", [])]
        except Exception:
            return []

    def is_configured(self) -> bool:
        return bool(self._creds_path and self._folder_id and os.path.exists(self._creds_path))


class MemorySyncManager:
    """
    Manages memory synchronization to cloud storage.

    Tracks sync state, queues uploads, and maintains a sync log.
    Falls back to local sync when cloud is not configured.
    """

    def __init__(self):
        self._sync_log: list[dict] = []
        os.makedirs(SYNC_DIR, exist_ok=True)

        # Try Google Drive, fallback to local
        gdrive = GoogleDriveSync()
        if gdrive.is_configured():
            self._backend = gdrive
            self._backend_name = "google_drive"
            logger.info("Using Google Drive for memory sync")
        else:
            self._backend = LocalSync()
            self._backend_name = "local"
            logger.info("Using local filesystem for memory sync")

        self._load_log()

    def _load_log(self) -> None:
        if os.path.exists(SYNC_LOG):
            try:
                with open(SYNC_LOG, "r", encoding="utf-8") as f:
                    self._sync_log = json.load(f)
            except Exception:
                self._sync_log = []

    def _save_log(self) -> None:
        with open(SYNC_LOG, "w", encoding="utf-8") as f:
            json.dump(self._sync_log, f, indent=2, default=str)

    def sync_document(self, filepath: str, category: str = "sessions") -> bool:
        """Sync a memory document to the cloud backend."""
        filename = os.path.basename(filepath)
        remote_path = os.path.join(category, filename)

        success = self._backend.upload(filepath, remote_path)

        self._sync_log.append({
            "file": filename,
            "category": category,
            "backend": self._backend_name,
            "success": success,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self._save_log()

        if success:
            logger.info(f"Synced: {filename} → {self._backend_name}/{category}")
        return success

    def get_stats(self) -> dict:
        return {
            "backend": self._backend_name,
            "total_synced": sum(1 for l in self._sync_log if l.get("success")),
            "total_failed": sum(1 for l in self._sync_log if not l.get("success")),
            "configured": self._backend.is_configured(),
        }
