"""Admin content management: coverage dashboard and domain content status.

All endpoints require the admin role. They report honest, verified coverage
per academic domain so content managers can see where the knowledge base is
complete and where it is incomplete. No domain is marked ready merely because
its name appears in the catalog.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.deps import get_db_session, get_current_admin_user
from app.models.course import User
from app.models.academic import AcademicSource, SourceChunk
from app.models.adaptive_learning import (
    AcademicDomain,
    Subject,
    Concept,
)
from app.models.content import LessonVersion, LearningObjective
from app.models.study import Assessment, Topic
from app.models.course import Course, Lesson
from app.schemas.admin import (
    ContentCoverageRead,
    DomainCoverageRead,
)

router = APIRouter(prefix="/admin/content", tags=["admin-content"])


def _readiness(is_complete: bool, concepts: int, chunks: int) -> str:
    if is_complete and concepts > 0 and chunks > 0:
        return "ready"
    if concepts > 0 or chunks > 0:
        return "partial"
    return "not_ready"


@router.get("/coverage", response_model=ContentCoverageRead, summary="Content coverage dashboard for all academic domains.")
def content_coverage(
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_admin_user),
):
    """Report honest content coverage for every academic domain.

    A domain is ``ready`` only when it has verified+ingested sources with
    extractable chunks AND authored concept content. Otherwise it is
    ``partial`` or ``not_ready``.
    """
    domains = (
        db.query(AcademicDomain)
        .order_by(AcademicDomain.order_index.asc(), AcademicDomain.key.asc())
        .all()
    )

    # Verified + ingested sources per domain.
    source_rows = (
        db.query(
            AcademicSource.domain,
            func.count(AcademicSource.id).label("total"),
            func.count(AcademicSource.id).filter(
                AcademicSource.verification_status == "VERIFIED"
            ).label("verified"),
            func.count(AcademicSource.id).filter(
                AcademicSource.ingestion_status.in_(["ingested", "partial"])
            ).label("ingested"),
        )
        .group_by(AcademicSource.domain)
        .all()
    )
    source_by_domain = {row.domain: row for row in source_rows}

    # Chunks per domain.
    chunk_rows = (
        db.query(AcademicSource.domain, func.count(SourceChunk.id).label("chunks"))
        .join(SourceChunk, SourceChunk.source_id == AcademicSource.id, isouter=True)
        .group_by(AcademicSource.domain)
        .all()
    )
    chunk_by_domain = {row.domain: row.chunks for row in chunk_rows}

    # Concepts per domain (via subjects).
    concept_rows = (
        db.query(AcademicDomain.key, func.count(Concept.id).label("concepts"))
        .join(Subject, Subject.domain_id == AcademicDomain.id, isouter=True)
        .join(Concept, Concept.subject_id == Subject.id, isouter=True)
        .filter(Concept.is_active.is_(True))
        .group_by(AcademicDomain.key)
        .all()
    )
    concept_by_domain = {row.key: row.concepts for row in concept_rows}

    # Published lessons per domain (course -> topic -> lesson -> version).
    lesson_rows = (
        db.query(Course.subject_domain, func.count(LessonVersion.id).label("lessons"))
        .join(Topic, Topic.course_id == Course.id, isouter=True)
        .join(Lesson, Lesson.topic_id == Topic.id, isouter=True)
        .join(
            LessonVersion,
            LessonVersion.lesson_id == Lesson.id,
            isouter=True,
        )
        .group_by(Course.subject_domain)
        .all()
    )
    lesson_by_domain = {row.subject_domain: row.lessons for row in lesson_rows if row.subject_domain}

    domain_reads: list[DomainCoverageRead] = []
    ready_count = 0
    for domain in domains:
        src = source_by_domain.get(domain.key)
        verified = src.verified if src else 0
        ingested = src.ingested if src else 0
        chunks = chunk_by_domain.get(domain.key, 0)
        concepts = concept_by_domain.get(domain.key, 0)
        lessons = lesson_by_domain.get(domain.key, 0)
        is_complete = verified >= 1 and ingested >= 1 and chunks > 0 and concepts > 0
        readiness = _readiness(is_complete, concepts, chunks)
        if readiness == "ready":
            ready_count += 1
        domain_reads.append(
            DomainCoverageRead(
                key=domain.key,
                label=domain.label,
                is_active=domain.is_active,
                verified_sources=verified,
                ingested_sources=ingested,
                total_chunks=chunks,
                total_concepts=concepts,
                published_lessons=lessons,
                learning_objectives=0,
                assessments=0,
                is_complete=is_complete,
                readiness=readiness,
            )
        )

    return ContentCoverageRead(
        domains=domain_reads,
        total_domains=len(domain_reads),
        ready_domains=ready_count,
        generated_at=datetime.now(timezone.utc),
    )


@router.get("/domains", summary="List academic domains with admin edit flags.")
def list_admin_domains(
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_admin_user),
):
    domains = (
        db.query(AcademicDomain)
        .order_by(AcademicDomain.order_index.asc(), AcademicDomain.key.asc())
        .all()
    )
    return [
        {
            "id": d.id,
            "key": d.key,
            "label": d.label,
            "description": d.description,
            "is_active": d.is_active,
            "order_index": d.order_index,
        }
        for d in domains
    ]
