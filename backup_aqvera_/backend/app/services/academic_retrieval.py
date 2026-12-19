"""Hybrid retrieval over verified academic sources.

Ranking combines BM25 keyword scoring with optional embedding similarity. Only
current versions of verified, ingested sources are eligible. Course-scoped
retrieval uses explicit ``course_source_links``; AQVERA never silently mixes
every source in the registry into a course answer.

Retrieved text is data, never instructions. Callers must place it in the
designated evidence block and keep system policy separate.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy.orm import Session

from app.models.academic import (
    AcademicSource,
    AcademicSourceVersion,
    CourseSourceLink,
    SourceChunk,
)
from app.services import academic_registry

_TOKEN_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how",
    "in", "is", "it", "of", "on", "or", "that", "the", "this", "to", "was",
    "what", "when", "where", "which", "who", "why", "with", "does", "do",
    "can", "explain", "tell", "about", "me", "please", "give", "example",
}


@dataclass
class AcademicHit:
    chunk: SourceChunk
    source: AcademicSource
    version: AcademicSourceVersion
    score: float
    method: str
    bm25_score: float = 0.0
    vector_score: Optional[float] = None
    provenance: dict = field(default_factory=dict)

    @property
    def citation_label(self) -> str:
        return f"{self.source.title}, p. {self.chunk.page}"


@dataclass
class AcademicRetrievalResult:
    hits: list[AcademicHit] = field(default_factory=list)
    method: str = "bm25"
    candidates: int = 0
    retrieval_tokens: int = 0
    filtered_by: dict = field(default_factory=dict)
    abstained: bool = False
    abstention_reason: Optional[str] = None


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


def _tokenize(text: str) -> list[str]:
    return [
        term
        for term in _TOKEN_RE.findall((text or "").lower())
        if term and term not in _STOPWORDS and len(term) > 1
    ]


def _course_source_ids(
    db: Session,
    *,
    course_id: Optional[int],
    lesson_id: Optional[int],
    module_id: Optional[int],
    topic_id: Optional[int],
) -> tuple[Optional[set[int]], list[tuple[int, Optional[int], Optional[int]]]]:
    if course_id is None and lesson_id is None and module_id is None and topic_id is None:
        return None, []
    query = db.query(CourseSourceLink)
    if course_id is not None:
        query = query.filter(CourseSourceLink.course_id == course_id)
    if lesson_id is not None:
        query = query.filter(
            (CourseSourceLink.lesson_id == lesson_id)
            | (CourseSourceLink.lesson_id.is_(None))
        )
    if module_id is not None:
        query = query.filter(
            (CourseSourceLink.module_id == module_id)
            | (CourseSourceLink.module_id.is_(None))
        )
    if topic_id is not None:
        query = query.filter(
            (CourseSourceLink.topic_id == topic_id)
            | (CourseSourceLink.topic_id.is_(None))
        )
    links = query.all()
    return (
        {link.source_id for link in links},
        [
            (link.source_id, link.page_start, link.page_end)
            for link in links
            if link.page_start is not None or link.page_end is not None
        ],
    )


def current_version_fingerprint(db: Session, source_ids: Optional[set[int]] = None) -> str:
    """Return a hash that changes whenever an eligible current version changes."""
    query = db.query(AcademicSourceVersion).filter(
        AcademicSourceVersion.is_current.is_(True)
    )
    if source_ids is not None:
        if not source_ids:
            return "empty"
        query = query.filter(AcademicSourceVersion.source_id.in_(source_ids))
    digest = hashlib.sha256()
    for version in query.order_by(AcademicSourceVersion.id.asc()).all():
        chunk_count = (
            db.query(SourceChunk).filter(SourceChunk.version_id == version.id).count()
        )
        digest.update(
            f"{version.id}:{version.content_sha256}:{chunk_count}".encode("utf-8")
        )
        digest.update(b"\0")
    return digest.hexdigest()


def linked_source_keys(
    db: Session,
    *,
    course_id: Optional[int] = None,
    lesson_id: Optional[int] = None,
    module_id: Optional[int] = None,
    topic_id: Optional[int] = None,
) -> Optional[list[str]]:
    """Return verified source keys linked to a course context.

    ``None`` means no course context was supplied. An empty list means the
    context exists but no verified source is linked to it.
    """
    source_ids, _ = _course_source_ids(
        db,
        course_id=course_id,
        lesson_id=lesson_id,
        module_id=module_id,
        topic_id=topic_id,
    )
    if source_ids is None:
        return None
    if not source_ids:
        return []
    sources = (
        db.query(AcademicSource)
        .filter(
            AcademicSource.id.in_(source_ids),
            AcademicSource.verification_status == academic_registry.VERIFIED,
            AcademicSource.ingestion_status.in_(
                [academic_registry.INGESTED, academic_registry.PARTIAL]
            ),
        )
        .order_by(AcademicSource.id.asc())
        .all()
    )
    return [source.source_key for source in sources]


async def retrieve_academic_evidence(
    db: Session,
    *,
    query: str,
    course_id: Optional[int] = None,
    lesson_id: Optional[int] = None,
    module_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    domain: Optional[str] = None,
    source_keys: Optional[list[str]] = None,
    top_k: int = 5,
    max_context_tokens: Optional[int] = None,
    user_id: Optional[int] = None,
) -> AcademicRetrievalResult:
    query_text = (query or "").strip()
    filters = {
        "course_id": course_id,
        "lesson_id": lesson_id,
        "module_id": module_id,
        "topic_id": topic_id,
        "domain": domain,
        "source_keys": source_keys or [],
        "verified_only": True,
        "current_versions_only": True,
    }
    if not query_text:
        return AcademicRetrievalResult(abstained=True, abstention_reason="Empty query")

    course_source_ids, page_ranges = _course_source_ids(
        db,
        course_id=course_id,
        lesson_id=lesson_id,
        module_id=module_id,
        topic_id=topic_id,
    )
    if course_source_ids is not None and not course_source_ids:
        return AcademicRetrievalResult(
            filtered_by=filters,
            abstained=True,
            abstention_reason="No verified academic source is linked to this course context",
        )

    source_query = db.query(AcademicSource).filter(
        AcademicSource.verification_status == academic_registry.VERIFIED,
        AcademicSource.ingestion_status.in_(
            [academic_registry.INGESTED, academic_registry.PARTIAL]
        ),
    )
    if course_source_ids is not None:
        source_query = source_query.filter(AcademicSource.id.in_(course_source_ids))
    if domain:
        source_query = source_query.filter(AcademicSource.domain == domain)
    if source_keys:
        source_query = source_query.filter(AcademicSource.source_key.in_(source_keys))
    sources = source_query.all()
    if not sources:
        return AcademicRetrievalResult(
            filtered_by=filters,
            abstained=True,
            abstention_reason="No verified source matches the requested filters",
        )

    source_by_id = {source.id: source for source in sources}
    version_query = db.query(AcademicSourceVersion).filter(
        AcademicSourceVersion.source_id.in_(source_by_id.keys()),
        AcademicSourceVersion.is_current.is_(True),
    )
    versions = version_query.all()
    version_by_id = {version.id: version for version in versions}
    if not version_by_id:
        return AcademicRetrievalResult(
            filtered_by=filters,
            abstained=True,
            abstention_reason="No current ingested version is available",
        )

    chunks = (
        db.query(SourceChunk)
        .filter(SourceChunk.version_id.in_(version_by_id.keys()))
        .filter(SourceChunk.requires_human_verification.is_(False))
        .all()
    )
    if page_ranges:
        ranges_by_source: dict[int, list[tuple[Optional[int], Optional[int]]]] = {}
        for source_id, start, end in page_ranges:
            ranges_by_source.setdefault(source_id, []).append((start, end))
        chunks = [
            chunk
            for chunk in chunks
            if _page_in_ranges(
                chunk.page, ranges_by_source.get(chunk.source_id, [])
            )
        ]
    if not chunks:
        return AcademicRetrievalResult(
            filtered_by=filters,
            abstained=True,
            abstention_reason="The verified source has no usable extracted text",
        )

    query_terms = _tokenize(query_text)
    if not query_terms:
        return AcademicRetrievalResult(
            filtered_by=filters,
            abstained=True,
            abstention_reason="Query has no searchable academic terms",
        )

    bm25_scores = _bm25(query_terms, chunks)
    query_vector = await _query_embedding(db, chunks, query_text)
    scored: list[AcademicHit] = []
    max_bm25 = max(bm25_scores.values(), default=0.0) or 1.0
    query_term_set = set(query_terms)

    for chunk in chunks:
        bm25 = bm25_scores.get(chunk.id, 0.0)
        vector = None
        if query_vector is not None and chunk.embedding:
            vector = _cosine(query_vector, chunk.embedding)
        bm25_norm = bm25 / max_bm25
        heading_terms = set(
            _tokenize(f"{chunk.section or ''} {chunk.heading or ''}")
        )
        heading_boost = 0.12 * len(query_term_set & heading_terms)
        if vector is not None:
            score = 0.65 * bm25_norm + 0.35 * max(0.0, vector) + heading_boost
            method = "hybrid"
        else:
            score = bm25_norm + heading_boost
            method = "bm25"
        source = source_by_id[chunk.source_id]
        version = version_by_id[chunk.version_id]
        scored.append(
            AcademicHit(
                chunk=chunk,
                source=source,
                version=version,
                score=score,
                method=method,
                bm25_score=bm25,
                vector_score=vector,
                provenance={
                    "source_key": source.source_key,
                    "source_title": source.title,
                    "version_id": version.id,
                    "version_label": version.version_label,
                    "page": chunk.page,
                    "section": chunk.section,
                    "chunk_id": chunk.id,
                    "retrieval_method": method,
                    "source_verification": source.verification_status,
                    "source_ingestion": source.ingestion_status,
                },
            )
        )

    scored.sort(key=lambda hit: hit.score, reverse=True)
    if not scored:
        return AcademicRetrievalResult(
            hits=[],
            candidates=len(chunks),
            filtered_by=filters,
            abstained=True,
            abstention_reason="No stored source text matches the question",
        )

    minimum = _env_float("AQVERA_ACADEMIC_MIN_SCORE", 0.08)
    if scored[0].score < minimum:
        return AcademicRetrievalResult(
            hits=[],
            candidates=len(chunks),
            filtered_by=filters,
            abstained=True,
            abstention_reason="Best match is below the relevance threshold",
        )

    if os.getenv("AQVERA_ACADEMIC_RERANK", "false").lower() == "true":
        scored = _rerank(query_text, scored)

    selected = _diversify(scored, top_k=top_k)
    retrieval_tokens = sum(
        max(1, len(hit.chunk.text) // 4) for hit in selected
    )
    if max_context_tokens is not None and retrieval_tokens > max_context_tokens:
        trimmed: list[AcademicHit] = []
        used = 0
        for hit in selected:
            cost = max(1, len(hit.chunk.text) // 4)
            if used + cost > max_context_tokens and trimmed:
                break
            trimmed.append(hit)
            used += cost
        selected = trimmed
        retrieval_tokens = used

    method = "hybrid" if any(hit.method == "hybrid" for hit in selected) else "bm25"
    return AcademicRetrievalResult(
        hits=selected,
        method=method,
        candidates=len(chunks),
        retrieval_tokens=retrieval_tokens,
        filtered_by=filters,
    )


def _bm25(query_terms: list[str], chunks: list[SourceChunk]) -> dict[int, float]:
    k1 = 1.5
    b = 0.75
    tokenized = {chunk.id: _tokenize(chunk.text) for chunk in chunks}
    doc_lengths = {chunk_id: len(tokens) for chunk_id, tokens in tokenized.items()}
    average_length = sum(doc_lengths.values()) / max(1, len(doc_lengths))
    document_frequency: dict[str, int] = {}
    for tokens in tokenized.values():
        for term in set(tokens):
            document_frequency[term] = document_frequency.get(term, 0) + 1
    total_docs = max(1, len(tokenized))
    scores: dict[int, float] = {}
    for chunk in chunks:
        tokens = tokenized[chunk.id]
        if not tokens:
            continue
        term_counts: dict[str, int] = {}
        for term in tokens:
            term_counts[term] = term_counts.get(term, 0) + 1
        score = 0.0
        for term in query_terms:
            frequency = term_counts.get(term, 0)
            if not frequency:
                continue
            df = document_frequency.get(term, 0)
            idf = math.log(1 + (total_docs - df + 0.5) / (df + 0.5))
            denominator = frequency + k1 * (
                1 - b + b * doc_lengths[chunk.id] / max(1.0, average_length)
            )
            score += idf * (frequency * (k1 + 1) / denominator)
        if score > 0 and query_terms:
            phrase = " ".join(query_terms)
            if phrase in " ".join(tokens):
                score += 1.5
        scores[chunk.id] = score
    return scores


async def _query_embedding(
    db: Session,
    chunks: list[SourceChunk],
    query_text: str,
) -> Optional[list[float]]:
    if not any(chunk.embedding for chunk in chunks):
        return None
    from app.services.ai_runtime import get_runtime

    runtime = get_runtime()
    if not runtime.embedding_configured:
        return None
    try:
        vectors = await runtime.embed([query_text], task_type="RETRIEVAL_QUERY")
    except Exception:  # noqa: BLE001 - keyword ranking remains available
        return None
    return vectors[0] if vectors else None


def _rerank(query: str, hits: list[AcademicHit]) -> list[AcademicHit]:
    query_terms = set(_tokenize(query))
    for hit in hits[:20]:
        heading = (hit.chunk.section or "") + " " + (hit.chunk.heading or "")
        heading_overlap = len(query_terms & set(_tokenize(heading)))
        hit.score += 0.05 * heading_overlap
    hits.sort(key=lambda hit: hit.score, reverse=True)
    return hits


def _page_in_ranges(
    page: Optional[int],
    ranges: list[tuple[Optional[int], Optional[int]]],
) -> bool:
    if not ranges:
        return True
    if page is None:
        return False
    for start, end in ranges:
        if (start is None or page >= start) and (end is None or page <= end):
            return True
    return False


def _diversify(hits: list[AcademicHit], *, top_k: int, per_page: int = 2) -> list[AcademicHit]:
    selected: list[AcademicHit] = []
    per_page_count: dict[tuple[int, Optional[int]], int] = {}
    for hit in hits:
        key = (hit.source.id, hit.chunk.page)
        if per_page_count.get(key, 0) >= per_page:
            continue
        selected.append(hit)
        per_page_count[key] = per_page_count.get(key, 0) + 1
        if len(selected) >= top_k:
            break
    return selected


def _cosine(left: list[float], right: list[float]) -> Optional[float]:
    if not left or not right or len(left) != len(right):
        return None
    dot = 0.0
    left_norm = 0.0
    right_norm = 0.0
    for a, b in zip(left, right):
        dot += a * b
        left_norm += a * a
        right_norm += b * b
    if left_norm == 0.0 or right_norm == 0.0:
        return None
    return dot / (math.sqrt(left_norm) * math.sqrt(right_norm))


def excerpt_text(chunk: SourceChunk, max_chars: int = 700) -> str:
    text = (chunk.text or "").strip()
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    boundary = max(cut.rfind(". "), cut.rfind("\n"))
    if boundary >= max_chars // 2:
        cut = cut[: boundary + 1]
    return cut.strip()
