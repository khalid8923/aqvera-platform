"""Academic knowledge endpoints: registry, evidence, quotation verification.

Students can read source metadata, open a verified excerpt with its locator,
and ask the server to verify a quotation. No endpoint exposes provider keys,
local file paths, or unverified source text as if it were verified.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db_session
from app.models.academic import (
    AcademicSource,
    AcademicSourceVersion,
    CourseSourceLink,
    SourceChunk,
    SourceEvidence,
    SourcePage,
)
from app.models.course import User
from app.services import (
    academic_evidence,
    academic_registry,
    academic_retrieval,
    ai_accounting,
    ai_cache,
)

router = APIRouter(prefix="/academic", tags=["academic"])


class QuoteVerifyRequest(BaseModel):
    source_key: str = Field(min_length=1, max_length=128)
    quote: str = Field(min_length=1, max_length=8000)
    page: Optional[int] = Field(default=None, ge=1)
    version_id: Optional[int] = Field(default=None, ge=1)


def _source_metadata(source: AcademicSource) -> dict:
    return {
        "source_key": source.source_key,
        "title": source.title,
        "authors": source.authors or [],
        "publisher": source.publisher,
        "year": source.year,
        "edition": source.edition,
        "doi": source.doi,
        "url": source.url,
        "domain": source.domain,
        "domain_label": academic_registry.DOMAIN_LABELS.get(source.domain, source.domain),
        "topics": source.topics or [],
        "language": source.language,
        "source_type": source.source_type,
        "license_name": source.license_name,
        "license_url": source.license_url,
        "commercial_use_allowed": source.commercial_use_allowed,
        "ingestion_status": source.ingestion_status,
        "verification_status": source.verification_status,
        "verification_notes": source.verification_notes,
        "content_sha256": source.content_sha256,
        "last_verified_at": (
            source.last_verified_at.isoformat() if source.last_verified_at else None
        ),
    }


@router.get("/registry/summary")
def registry_summary(
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
):
    summary = academic_registry.registry_summary(db)
    summary["domain_labels"] = academic_registry.DOMAIN_LABELS
    summary["cache"] = ai_cache.cache_stats()
    return summary


@router.get("/sources")
def list_sources(
    domain: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    ingestion_status: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
):
    query = db.query(AcademicSource)
    if domain:
        query = query.filter(AcademicSource.domain == domain)
    if verification_status:
        query = query.filter(AcademicSource.verification_status == verification_status)
    if ingestion_status:
        query = query.filter(AcademicSource.ingestion_status == ingestion_status)
    sources = query.order_by(AcademicSource.domain.asc(), AcademicSource.title.asc()).limit(limit).all()
    return {
        "sources": [_source_metadata(source) for source in sources],
        "domains": academic_registry.DOMAIN_LABELS,
    }


@router.get("/sources/{source_key}")
def source_detail(
    source_key: str,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
):
    source = academic_registry.get_source(db, source_key)
    if source is None:
        raise HTTPException(status_code=404, detail="Academic source not found")
    versions = (
        db.query(AcademicSourceVersion)
        .filter(AcademicSourceVersion.source_id == source.id)
        .order_by(AcademicSourceVersion.id.desc())
        .all()
    )
    version_payload = []
    for version in versions:
        version_payload.append(
            {
                "version_id": version.id,
                "version_label": version.version_label,
                "content_sha256": version.content_sha256,
                "page_count": version.page_count,
                "extraction_method": version.extraction_method,
                "extraction_status": version.extraction_status,
                "is_current": version.is_current,
                "verified_at": (
                    version.verified_at.isoformat() if version.verified_at else None
                ),
                "pages": (
                    db.query(SourcePage)
                    .filter(SourcePage.version_id == version.id)
                    .count()
                ),
                "chunks": (
                    db.query(SourceChunk)
                    .filter(SourceChunk.version_id == version.id)
                    .count()
                ),
            }
        )
    return {
        "source": _source_metadata(source),
        "versions": version_payload,
    }


@router.get("/courses/{course_id}/sources")
def course_sources(
    course_id: int,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
):
    links = (
        db.query(CourseSourceLink)
        .filter(CourseSourceLink.course_id == course_id)
        .all()
    )
    source_ids = {link.source_id for link in links}
    sources = (
        db.query(AcademicSource)
        .filter(AcademicSource.id.in_(source_ids))
        .all()
        if source_ids
        else []
    )
    return {
        "course_id": course_id,
        "links": [
            {
                "lesson_id": link.lesson_id,
                "topic_id": link.topic_id,
                "module_id": link.module_id,
                "source_key": next(
                    (
                        source.source_key
                        for source in sources
                        if source.id == link.source_id
                    ),
                    None,
                ),
                "topic_label": link.topic_label,
            }
            for link in links
        ],
        "sources": [_source_metadata(source) for source in sources],
    }


@router.get("/evidence/{evidence_id}")
def evidence_detail(
    evidence_id: int,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
):
    try:
        return academic_evidence.evidence_payload(db, evidence_id)
    except academic_evidence.QuoteVerificationError as exc:
        raise HTTPException(status_code=404, detail=exc.reason) from exc


@router.post("/quotes/verify")
def verify_quote(
    request: QuoteVerifyRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    try:
        verification = academic_evidence.verify_quote(
            db,
            source_key=request.source_key,
            quote=request.quote,
            page=request.page,
            version_id=request.version_id,
            user_id=current_user.id,
        )
    except academic_evidence.QuoteVerificationError as exc:
        raise HTTPException(status_code=422, detail=exc.reason) from exc

    db.commit()
    evidence_id = verification.evidence.id if verification.evidence else None
    return {
        "verified": True,
        "method": verification.method,
        "evidence_id": evidence_id,
        "source_key": verification.source.source_key,
        "source_title": verification.source.title,
        "version_id": verification.version.id,
        "version_label": verification.version.version_label,
        "stale_version": verification.stale_version,
        "page": verification.page,
        "section": verification.section,
        "heading": verification.heading,
        "char_start": verification.char_start,
        "char_end": verification.char_end,
        "stored_wording": verification.quote_text,
        "quote_sha256": (
            verification.evidence.quote_sha256 if verification.evidence else None
        ),
    }


@router.get("/courses/{course_id}/lessons/{lesson_id}/evidence")
async def lesson_evidence(
    course_id: int,
    lesson_id: int,
    q: str = Query(min_length=2, max_length=1000),
    top_k: int = Query(default=3, ge=1, le=10),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    result = await academic_retrieval.retrieve_academic_evidence(
        db,
        query=q,
        course_id=course_id,
        lesson_id=lesson_id,
        top_k=top_k,
        user_id=current_user.id,
    )
    from app.services.academic_grounding import prepare_evidence_refs

    refs = prepare_evidence_refs(db, result.hits, user_id=current_user.id)
    return {
        "query": q,
        "method": result.method,
        "abstained": result.abstained,
        "abstention_reason": result.abstention_reason,
        "retrieval_tokens": result.retrieval_tokens,
        "evidence": [
            {
                **ref.as_source_payload(),
                "excerpt": ref.excerpt,
                "heading": ref.heading,
            }
            for ref in refs
        ],
    }


@router.get("/usage/summary")
def usage_summary(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return ai_accounting.usage_summary(db, current_user.id, days=days)
