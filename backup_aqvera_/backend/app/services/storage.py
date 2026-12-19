"""File storage service: Supabase Storage with local filesystem fallback.

When Supabase is configured (SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY),
uploads go to a private Supabase Storage bucket and are served via signed
URLs. When Supabase is not configured, files fall back to the local
``data/uploads`` directory for development.
"""

from __future__ import annotations

import os
import shutil
import uuid
from typing import Optional, Tuple

from app.core.config import settings

UPLOAD_DIR = "data/uploads"


class StorageService:
    """Abstracts file storage behind Supabase Storage or local disk."""

    def __init__(self) -> None:
        self._supabase = None
        self._bucket = settings.SUPABASE_STORAGE_BUCKET
        if settings.supabase_configured:
            try:
                from supabase import create_client

                self._supabase = create_client(
                    settings.SUPABASE_URL,
                    settings.SUPABASE_SERVICE_ROLE_KEY,
                )
            except Exception:  # pragma: no cover - defensive
                self._supabase = None

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def upload(
        self,
        file_content: bytes,
        original_filename: str,
    ) -> Tuple[str, str]:
        """Store a file.

        Returns (stored_filename, storage_path). ``storage_path`` is an opaque
        identifier used later by :meth:`signed_url` / :meth:`download`.
        """
        stored_filename = f"{uuid.uuid4().hex}_{original_filename}"

        if self._supabase is not None:
            self._upload_supabase(stored_filename, file_content)
            return stored_filename, stored_filename

        return self._upload_local(stored_filename, original_filename, file_content)

    def signed_url(self, storage_path: str, expires_in: int = 3600) -> Optional[str]:
        """Return a time-limited URL to retrieve ``storage_path``."""
        if self._supabase is not None:
            return self._signed_url_supabase(storage_path, expires_in)
        return self._signed_url_local(storage_path)

    def download(self, storage_path: str) -> Optional[bytes]:
        """Return raw file bytes for ``storage_path``."""
        if self._supabase is not None:
            return self._download_supabase(storage_path)
        return self._download_local(storage_path)

    def delete(self, storage_path: str) -> bool:
        """Delete ``storage_path``. Returns True if removed."""
        if self._supabase is not None:
            return self._delete_supabase(storage_path)
        return self._delete_local(storage_path)

    # ------------------------------------------------------------------ #
    # Supabase Storage backend
    # ------------------------------------------------------------------ #

    def _ensure_bucket(self) -> None:
        """Create the storage bucket if it does not exist (private by default)."""
        if self._supabase is None:
            return
        try:
            buckets = self._supabase.storage.list_buckets()
            names = [b.name for b in buckets]
            if self._bucket not in names:
                self._supabase.storage.create_bucket(
                    self._bucket,
                    {"public": False},
                )
        except Exception:  # pragma: no cover - bucket may already exist
            pass

    def _upload_supabase(self, stored_filename: str, file_content: bytes) -> None:
        self._ensure_bucket()
        self._supabase.storage.from_(self._bucket).upload(
            stored_filename,
            file_content,
            {"content-type": "application/octet-stream", "upsert": False},
        )

    def _signed_url_supabase(self, storage_path: str, expires_in: int) -> Optional[str]:
        try:
            result = self._supabase.storage.from_(self._bucket).create_signed_url(
                storage_path,
                expires_in,
            )
            if isinstance(result, dict):
                return result.get("signedURL")
            return getattr(result, "signed_url", None)
        except Exception:
            return None

    def _download_supabase(self, storage_path: str) -> Optional[bytes]:
        try:
            return self._supabase.storage.from_(self._bucket).download(storage_path)
        except Exception:
            return None

    def _delete_supabase(self, storage_path: str) -> bool:
        try:
            self._supabase.storage.from_(self._bucket).remove([storage_path])
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------ #
    # Local filesystem fallback
    # ------------------------------------------------------------------ #

    def _upload_local(
        self,
        stored_filename: str,
        original_filename: str,
        file_content: bytes,
    ) -> Tuple[str, str]:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        storage_path = os.path.join(UPLOAD_DIR, stored_filename)
        with open(storage_path, "wb") as f:
            f.write(file_content)
        return stored_filename, storage_path

    def _signed_url_local(self, storage_path: str) -> Optional[str]:
        """Local storage has no signed URLs; return the filesystem path."""
        if os.path.exists(storage_path):
            return storage_path
        return None

    def _download_local(self, storage_path: str) -> Optional[bytes]:
        try:
            with open(storage_path, "rb") as f:
                return f.read()
        except OSError:
            return None

    def _delete_local(self, storage_path: str) -> bool:
        try:
            if os.path.exists(storage_path):
                os.remove(storage_path)
                return True
        except OSError:
            pass
        return False


storage_service = StorageService()
