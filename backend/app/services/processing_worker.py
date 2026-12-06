"""Persistent background processing worker.

Replaces the fragile in-process daemon-thread registry with a
database-backed worker that survives server restarts.

The worker polls the ``processing_jobs`` table for pending jobs, processes
them (text extraction + chunking), and persists status back to the database.
On startup it recovers jobs left ``in_progress`` by a previous crash.
"""

from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Optional

from app.db.session import SessionLocal
from app.models.material import MaterialChunk, ProcessingJob, UploadedMaterial
from app.services import material as material_service
from app.services import material_processing


class ProcessingWorker:
    """Single-threaded background worker for material processing jobs."""

    def __init__(self, poll_interval: float = 0.5) -> None:
        self.poll_interval = poll_interval
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._processing: set[int] = set()

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop.clear()
            self._thread = threading.Thread(
                target=self._run, name="aqvera-processing-worker", daemon=True
            )
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        with self._lock:
            thread = self._thread
        if thread is not None:
            thread.join(timeout=5)

    # ------------------------------------------------------------------ #
    # Main loop
    # ------------------------------------------------------------------ #

    def _run(self) -> None:
        self._recover_stale_jobs()
        while not self._stop.is_set():
            try:
                self._process_next_job()
            except Exception:  # pragma: no cover - worker must never die
                pass
            self._stop.wait(self.poll_interval)

    def _recover_stale_jobs(self) -> None:
        """Mark jobs left ``in_progress`` by a crashed worker as pending."""
        db = SessionLocal()
        try:
            stale = (
                db.query(ProcessingJob)
                .filter(ProcessingJob.status == "in_progress")
                .all()
            )
            for job in stale:
                job.status = "pending"
                job.started_at = None
                db.add(job)
            if stale:
                db.commit()
        finally:
            db.close()

    def _process_next_job(self) -> None:
        db = SessionLocal()
        try:
            job = (
                db.query(ProcessingJob)
                .filter(ProcessingJob.status == "pending")
                .order_by(ProcessingJob.created_at.asc())
                .first()
            )
            if job is None:
                return

            with self._lock:
                if job.id in self._processing:
                    return
                self._processing.add(job.id)

            try:
                self._run_job(db, job)
            finally:
                with self._lock:
                    self._processing.discard(job.id)
        finally:
            db.close()

    def _run_job(self, db: Session, job: ProcessingJob) -> None:
        material = material_service.get_material(db, job.material_id, 0)  # type: ignore[arg-type]
        # get_material filters by user_id; load without user filter for worker.
        material = (
            db.query(UploadedMaterial)
            .filter(UploadedMaterial.id == job.material_id)
            .first()
        )
        if material is None:
            job.status = "failed"
            job.failure_reason = "Material not found"
            job.completed_at = datetime.now(timezone.utc)
            db.add(job)
            db.commit()
            return

        # Avoid reprocessing an already completed material.
        if material.status == "completed":
            job.status = "completed"
            job.progress = 100
            job.completed_at = datetime.now(timezone.utc)
            db.add(job)
            db.commit()
            return

        job.status = "in_progress"
        job.started_at = datetime.now(timezone.utc)
        db.add(job)
        db.commit()

        try:
            text = material_processing.extract_text(
                material.storage_path, material.content_type
            )
            if not text or not text.strip():
                material.status = "failed"
                material.failure_reason = "No text could be extracted from this file."
                db.add(material)
                job.status = "failed"
                job.failure_reason = "No text extracted"
                job.completed_at = datetime.now(timezone.utc)
                db.add(job)
                db.commit()
                return

            chunks = material_processing.chunk_text(
                text, material.id, material.user_id
            )

            db.query(MaterialChunk).filter(
                MaterialChunk.material_id == material.id
            ).delete()

            for chunk_data in chunks:
                chunk = MaterialChunk(
                    material_id=material.id,
                    user_id=material.user_id,
                    chunk_index=chunk_data["chunk_index"],
                    text=chunk_data["text"],
                    section=chunk_data.get("section"),
                    page=chunk_data.get("page"),
                    word_count=chunk_data["word_count"],
                )
                db.add(chunk)

            material.status = "completed"
            job.status = "completed"
            job.progress = 100
            job.completed_at = datetime.now(timezone.utc)
            db.add(material)
            db.add(job)
            db.commit()
        except Exception as exc:  # noqa: BLE001
            job.retry_count = (job.retry_count or 0) + 1
            if job.retry_count >= (job.max_retries or 3):
                material.status = "failed"
                material.failure_reason = str(exc)
                job.status = "failed"
                job.failure_reason = str(exc)
                job.completed_at = datetime.now(timezone.utc)
            else:
                job.status = "pending"
                job.started_at = None
            db.add(material)
            db.add(job)
            db.commit()
