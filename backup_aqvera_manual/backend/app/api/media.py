"""Media job API: asynchronous video/podcast generation job management.

Jobs follow queued -> processing -> completed / failed / cancelled. Students
own their jobs and can only see their own; admins see all. No media is
generated here — this is the tracking and status layer. Actual generation
depends on configured providers (reported by /api/providers/capabilities).
"""

from __future__ import annotations

from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_db_session, get_current_user, get_current_admin_user
from app.models.course import User
from app.models.media import MediaJob
from app.schemas.admin import (
    MediaJobBase,
    MediaJobCreate,
    MediaJobUpdate,
    MediaJobRead,
)

router = APIRouter(prefix="/media/jobs", tags=["media-jobs"])


def _job_read(job: MediaJob) -> MediaJobRead:
    return MediaJobRead.model_validate(job)


@router.post(
    "", response_model=MediaJobRead, status_code=status.HTTP_201_CREATED, summary="Create a media-generation job."
)
def create_media_job(
    job_in: MediaJobCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    key = job_in.idempotency_key or str(uuid4())
    # Idempotency: return existing job with same key for this user.
    existing = (
        db.query(MediaJob)
        .filter(MediaJob.user_id == current_user.id, MediaJob.idempotency_key == key)
        .first()
    )
    if existing is not None:
        return _job_read(existing)
    job = MediaJob(
        user_id=current_user.id,
        job_type=job_in.job_type,
        domain_key=job_in.domain_key,
        title=job_in.title,
        status="queued",
        progress=0,
        idempotency_key=key,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return _job_read(job)


@router.get("", response_model=list[MediaJobRead], summary="List media jobs.")
def list_media_jobs(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    status_filter: Optional[str] = Query(None, alias="status"),
    job_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
):
    query = db.query(MediaJob)
    is_admin = getattr(current_user, "role", "student") == "admin"
    # Students see only their own jobs; admins see all.
    if not is_admin:
        query = query.filter(MediaJob.user_id == current_user.id)
    if status_filter:
        query = query.filter(MediaJob.status == status_filter)
    if job_type:
        query = query.filter(MediaJob.job_type == job_type)
    query = query.order_by(MediaJob.created_at.desc()).limit(limit)
    return [_job_read(j) for j in query.all()]


@router.get("/{job_id}", response_model=MediaJobRead, summary="Get a media job by id.")
def get_media_job(
    job_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    job = db.query(MediaJob).filter(MediaJob.id == job_id).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Media job not found")
    is_admin = getattr(current_user, "role", "student") == "admin"
    if not is_admin and job.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Media job not found")
    return _job_read(job)


@router.patch("/{job_id}", response_model=MediaJobRead, summary="Update a media job (system/admin).")
def update_media_job(
    job_id: int,
    update: MediaJobUpdate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_admin_user),
):
    job = db.query(MediaJob).filter(MediaJob.id == job_id).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Media job not found")
    if update.status is not None:
        job.status = update.status
        if update.status == "processing" and not job.started_at:
            from datetime import datetime, timezone

            job.started_at = datetime.now(timezone.utc)
        if update.status in ("completed", "failed", "cancelled"):
            from datetime import datetime, timezone

            job.completed_at = datetime.now(timezone.utc)
    if update.progress is not None:
        job.progress = update.progress
    if update.error_message is not None:
        job.error_message = update.error_message
    if update.result_payload is not None:
        job.result_payload = update.result_payload
    db.add(job)
    db.commit()
    db.refresh(job)
    return _job_read(job)
