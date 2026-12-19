"""Content processing API routes: material upload, processing status."""

from __future__ import annotations

import os
import shutil
import threading
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.core.deps import get_db_session, get_current_user
from app.models.course import Course, User
from app.models.material import UploadedMaterial, ProcessingJob, MaterialChunk
from app.schemas.material import (
    MaterialUploadResponse,
    MaterialRead,
    ProcessingJobRead,
    MaterialStatus,
    MaterialChunkRead,
    MaterialChunkCreate,
    MaterialSearchRequest,
    MaterialSearchResult,
)
from app.services import material as material_service
from app.services import material_processing
from app.services.processing_worker import ProcessingWorker

router = APIRouter(prefix="/materials", tags=["materials"])

# Persistent background worker: starts with the app in main.py and polls the
# processing_jobs table, so no in-memory thread registry is needed.
processing_worker: Optional[ProcessingWorker] = None


def ensure_worker() -> ProcessingWorker:
    """Return the singleton worker, starting it on first use."""
    global processing_worker
    if processing_worker is None:
        processing_worker = ProcessingWorker()
        processing_worker.start()
    return processing_worker


@router.post("/upload", response_model=MaterialUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_material(
    file: UploadFile = File(...),
    course_id: Optional[int] = Form(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Upload an academic material file.

    Validates file type/size, stores securely, computes SHA-256, creates
    a processing job. Processing runs asynchronously (status = uploaded).
    """
    content_type = file.content_type or "application/octet-stream"
    contents = await file.read()
    file_size = len(contents)

    error = material_service.validate_file(file.filename or "unknown", content_type, file_size)
    if error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)

    if course_id is not None:
        course = (
            db.query(Course)
            .filter(Course.id == course_id, Course.owner_id == current_user.id)
            .first()
        )
        if not course:
            raise HTTPException(status_code=404, detail="Course not found")

    # Check for duplicate by sha256 (computed in memory from uploaded bytes)
    sha256 = material_service.compute_sha256_from_bytes(contents)

    existing = (
        db.query(UploadedMaterial)
        .filter(UploadedMaterial.user_id == current_user.id, UploadedMaterial.sha256 == sha256)
        .first()
    )
    if existing:
        return MaterialUploadResponse(
            id=existing.id,
            original_filename=existing.original_filename,
            content_type=existing.content_type,
            file_size_bytes=existing.file_size_bytes,
            status=existing.status,
            created_at=existing.created_at,
        )

    # Store permanently via storage service (Supabase or local fallback)
    stored_filename, storage_path = material_service.store_file(contents, file.filename or "unknown")

    material = material_service.create_material(
        db,
        current_user.id,
        file.filename or "unknown",
        content_type,
        file_size,
        sha256,
        stored_filename,
        storage_path,
        course_id=course_id,
    )

    # Create extraction processing job
    job = material_service.create_processing_job(
        db, material.id, "extraction", idempotency_key=f"mat-{material.id}-extraction"
    )

    return MaterialUploadResponse(
        id=material.id,
        original_filename=material.original_filename,
        content_type=material.content_type,
        file_size_bytes=material.file_size_bytes,
        status=material.status,
        created_at=material.created_at,
    )


@router.get("", response_model=List[MaterialRead])
def list_materials(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    materials = material_service.list_materials(db, current_user.id)
    return materials


@router.get("/{material_id}", response_model=MaterialRead)
def get_material(
    material_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    material = material_service.get_material(db, material_id, current_user.id)
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")
    return material


@router.get("/{material_id}/status", response_model=MaterialStatus)
def get_material_status(
    material_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    material = material_service.get_material(db, material_id, current_user.id)
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")
    jobs = material_service.list_jobs_for_material(db, material_id)
    progress = 0
    if jobs:
        progress = sum(j.progress for j in jobs) // len(jobs)
    return MaterialStatus(
        material_id=material.id,
        status=material.status,
        progress=progress,
        failure_reason=material.failure_reason,
        jobs=jobs,
    )


@router.get("/{material_id}/jobs", response_model=List[ProcessingJobRead])
def list_jobs(
    material_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    material = material_service.get_material(db, material_id, current_user.id)
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")
    return material_service.list_jobs_for_material(db, material_id)


@router.post("/{material_id}/process", response_model=MaterialUploadResponse, status_code=status.HTTP_200_OK)
def process_material(
    material_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Extract text from an uploaded material and create searchable chunks.

    Processing runs in a persistent background worker (DB-backed). The API
    returns immediately with the current material status; clients poll
    /materials/{id}/status for progress updates.
    """
    material = material_service.get_material(db, material_id, current_user.id)
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")

    # Ensure a processing job exists (idempotent) and let the worker pick it up.
    existing_job = (
        db.query(ProcessingJob)
        .filter(ProcessingJob.material_id == material_id)
        .order_by(ProcessingJob.created_at.desc())
        .first()
    )
    if existing_job is None or existing_job.status in ("failed", "cancelled"):
        material_service.create_processing_job(
            db,
            material_id,
            "extraction",
            idempotency_key=f"mat-{material_id}-extraction",
        )

    ensure_worker()

    return MaterialUploadResponse(
        id=material.id,
        original_filename=material.original_filename,
        content_type=material.content_type,
        file_size_bytes=material.file_size_bytes,
        status=material.status,
        created_at=material.created_at,
    )


@router.get("/{material_id}/chunks", response_model=List[MaterialChunkRead])
def list_chunks(
    material_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    material = material_service.get_material(db, material_id, current_user.id)
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")
    chunks = (
        db.query(MaterialChunk)
        .filter(MaterialChunk.material_id == material_id)
        .order_by(MaterialChunk.chunk_index)
        .all()
    )
    return chunks


@router.post("/search", response_model=List[MaterialSearchResult])
def search_materials(
    search: MaterialSearchRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Keyword search across the current user's material chunks."""
    query = search.query.strip()
    if not query:
        return []

    materials = material_service.list_materials(db, current_user.id)
    results: list[MaterialSearchResult] = []

    for material in materials:
        chunks = (
            db.query(MaterialChunk)
            .filter(MaterialChunk.material_id == material.id)
            .all()
        )
        matched = material_processing.keyword_search_chunks(query, chunks, top_k=search.top_k or 5)
        if matched:
            results.append(
                MaterialSearchResult(
                    material_id=material.id,
                    material_title=material.original_filename,
                    chunks=[MaterialChunkRead.model_validate(c) for c in matched],
                )
            )

    results.sort(
        key=lambda r: sum(len(c.text) for c in r.chunks),
        reverse=True,
    )
    return results[: search.limit or 10]
