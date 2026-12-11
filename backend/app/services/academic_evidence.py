"""Deterministic quotation verification and evidence records.

An LLM is never allowed to decide whether a quotation is authentic. Every
quotation shown to a student is checked against the stored page text of a
specific source version. If an exact match cannot be found, the quotation is
rejected. The stored evidence span is always the raw source text, never the
model's wording.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session

from app.models.academic import (
    AcademicSource,
    AcademicSourceVersion,
    SourceChunk,
    SourceEvidence,
    SourcePage,
)
from app.services import academic_registry

_WHITESPACE_RE = re.compile(r"\s+")
_WORD_RE = re.compile(r"\S+")

_LIGATURES = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "-",
}


class QuoteVerificationError(Exception):
    """Raised when a quote cannot be verified against stored source text."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass
class QuoteVerification:
    verified: bool
    method: Optional[str]
    source: AcademicSource
    version: AcademicSourceVersion
    page: Optional[int]
    section: Optional[str]
    heading: Optional[str]
    char_start: Optional[int]
    char_end: Optional[int]
    quote_text: Optional[str]
    chunk: Optional[SourceChunk]
    evidence: Optional[SourceEvidence]
    reason: Optional[str] = None
    stale_version: bool = False


def _max_quote_words() -> int:
    try:
        return max(20, int(os.getenv("AQVERA_MAX_QUOTE_WORDS", "120")))
    except ValueError:
        return 120


def _normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Collapse whitespace and fold common PDF typography while keeping a map."""
    normalized: list[str] = []
    mapping: list[int] = []
    in_space = False
    for index, char in enumerate(text):
        folded = _LIGATURES.get(char, char)
        for folded_char in folded:
            if folded_char.isspace():
                if in_space:
                    continue
                normalized.append(" ")
                mapping.append(index)
                in_space = True
            else:
                normalized.append(folded_char)
                mapping.append(index)
                in_space = False
    return "".join(normalized), mapping


def _fold_typography(text: str) -> str:
    return "".join(_LIGATURES.get(char, char) for char in text)


def _find_in_page(page: SourcePage, quote: str) -> Optional[tuple[str, int, int]]:
    exact = page.text.find(quote)
    if exact >= 0:
        return "exact_substring", exact, exact + len(quote)

    folded_quote = _fold_typography(quote)
    folded_page = _fold_typography(page.text)
    if folded_quote != quote:
        index = folded_page.find(folded_quote)
        if index >= 0 and len(folded_page) == len(page.text):
            return "unicode_normalized", index, index + len(folded_quote)

    normalized_page, mapping = _normalize_with_map(page.text)
    normalized_quote, _ = _normalize_with_map(quote)
    normalized_quote = normalized_quote.strip()
    if not normalized_quote:
        return None
    index = normalized_page.find(normalized_quote)
    if index < 0:
        return None
    start = mapping[index]
    end = mapping[index + len(normalized_quote) - 1] + 1
    return "whitespace_normalized", start, end


def verify_quote(
    db: Session,
    *,
    source_key: str,
    quote: str,
    version_id: Optional[int] = None,
    page: Optional[int] = None,
    user_id: Optional[int] = None,
    record: bool = True,
) -> QuoteVerification:
    source = (
        db.query(AcademicSource)
        .filter(AcademicSource.source_key == source_key)
        .first()
    )
    if source is None:
        raise QuoteVerificationError("Unknown academic source")

    if source.verification_status != academic_registry.VERIFIED:
        raise QuoteVerificationError("Source is not verified")

    version_query = db.query(AcademicSourceVersion).filter(
        AcademicSourceVersion.source_id == source.id
    )
    if version_id is not None:
        version = version_query.filter(AcademicSourceVersion.id == version_id).first()
    else:
        version = (
            version_query.filter(AcademicSourceVersion.is_current.is_(True))
            .order_by(AcademicSourceVersion.id.desc())
            .first()
        )
    if version is None:
        raise QuoteVerificationError("No ingested version for this source")

    cleaned = (quote or "").strip()
    if not cleaned:
        raise QuoteVerificationError("Quote is empty")
    if len(_WORD_RE.findall(cleaned)) > _max_quote_words():
        raise QuoteVerificationError(
            f"Quote exceeds the {_max_quote_words()}-word quotation limit"
        )

    pages_query = db.query(SourcePage).filter(SourcePage.version_id == version.id)
    if page is not None:
        pages_query = pages_query.filter(SourcePage.page_number == page)
    pages = pages_query.order_by(SourcePage.page_number.asc()).all()

    for page_record in pages:
        found = _find_in_page(page_record, cleaned)
        if found is None:
            continue
        method, char_start, char_end = found
        raw_quote = page_record.text[char_start:char_end]
        chunk = _best_chunk(
            db,
            version_id=version.id,
            page_number=page_record.page_number,
            char_start=char_start,
            char_end=char_end,
        )
        evidence = None
        if record:
            evidence = record_evidence(
                db,
                source=source,
                version=version,
                page=page_record,
                chunk=chunk,
                quote_text=raw_quote,
                char_start=char_start,
                char_end=char_end,
                kind="quote",
                method=method,
                user_id=user_id,
            )
        return QuoteVerification(
            verified=True,
            method=method,
            source=source,
            version=version,
            page=page_record.page_number,
            section=chunk.section if chunk else None,
            heading=chunk.heading if chunk else None,
            char_start=char_start,
            char_end=char_end,
            quote_text=raw_quote,
            chunk=chunk,
            evidence=evidence,
            stale_version=not version.is_current,
        )

    raise QuoteVerificationError(
        "Quote not found in the stored text of this source version"
        + (f" on page {page}" if page is not None else "")
    )


def _best_chunk(
    db: Session,
    *,
    version_id: int,
    page_number: int,
    char_start: int,
    char_end: int,
) -> Optional[SourceChunk]:
    chunks = (
        db.query(SourceChunk)
        .filter(
            SourceChunk.version_id == version_id,
            SourceChunk.page == page_number,
        )
        .all()
    )
    best = None
    best_overlap = 0
    for chunk in chunks:
        overlap = min(char_end, chunk.char_end) - max(char_start, chunk.char_start)
        if overlap > best_overlap:
            best = chunk
            best_overlap = overlap
    return best


def record_evidence(
    db: Session,
    *,
    source: AcademicSource,
    version: AcademicSourceVersion,
    page: Optional[SourcePage],
    chunk: Optional[SourceChunk],
    quote_text: str,
    char_start: int,
    char_end: int,
    kind: str,
    method: str,
    user_id: Optional[int] = None,
) -> SourceEvidence:
    quote_hash = hashlib.sha256(quote_text.encode("utf-8")).hexdigest()
    query = db.query(SourceEvidence).filter(
        SourceEvidence.chunk_id == (chunk.id if chunk else None),
        SourceEvidence.char_start == char_start,
        SourceEvidence.char_end == char_end,
        SourceEvidence.quote_sha256 == quote_hash,
    )
    existing = query.first()
    if existing is not None:
        return existing
    evidence = SourceEvidence(
        source_id=source.id,
        version_id=version.id,
        page_id=page.id if page else None,
        chunk_id=chunk.id if chunk else None,
        kind=kind,
        quote_text=quote_text,
        quote_sha256=quote_hash,
        char_start=char_start,
        char_end=char_end,
        page=page.page_number if page else (chunk.page if chunk else None),
        section=chunk.section if chunk else None,
        heading=chunk.heading if chunk else None,
        url=source.url,
        verification_method=method,
        verified=True,
        created_by_user_id=user_id,
    )
    db.add(evidence)
    db.flush()
    return evidence


def excerpt_for_chunk(
    db: Session,
    *,
    chunk: SourceChunk,
    source: AcademicSource,
    version: AcademicSourceVersion,
    max_words: int = 220,
    user_id: Optional[int] = None,
) -> SourceEvidence:
    """Create (or reuse) a deterministic excerpt evidence record for a chunk."""
    text = chunk.text
    matches = list(_WORD_RE.finditer(text))
    if len(matches) > max_words:
        end = matches[max_words - 1].end()
        text = text[:end]
    end_offset = chunk.char_start + len(text)
    page = (
        db.query(SourcePage)
        .filter(
            SourcePage.version_id == version.id,
            SourcePage.page_number == chunk.page,
        )
        .first()
    )
    return record_evidence(
        db,
        source=source,
        version=version,
        page=page,
        chunk=chunk,
        quote_text=text,
        char_start=chunk.char_start,
        char_end=end_offset,
        kind="excerpt",
        method="stored_excerpt",
        user_id=user_id,
    )


def evidence_payload(db: Session, evidence_id: int) -> dict:
    evidence = db.get(SourceEvidence, evidence_id)
    if evidence is None:
        raise QuoteVerificationError("Evidence not found")
    source = db.get(AcademicSource, evidence.source_id)
    version = db.get(AcademicSourceVersion, evidence.version_id)
    page_record = db.get(SourcePage, evidence.page_id) if evidence.page_id else None
    chunk = db.get(SourceChunk, evidence.chunk_id) if evidence.chunk_id else None
    if source is None or version is None:
        raise QuoteVerificationError("Evidence source is unavailable")

    excerpt: Optional[str] = evidence.quote_text
    suppression: Optional[str] = None
    if source.commercial_use_allowed is None:
        excerpt = None
        suppression = (
            "Excerpt suppressed: commercial-use permission has not been verified. "
            "Only source metadata and a link are shown."
        )
    elif source.commercial_use_allowed is False:
        suppression = (
            "Source is licensed for non-commercial use only. The excerpt is shown "
            "for academic quotation with attribution; bulk reuse is not permitted."
        )

    return {
        "evidence_id": evidence.id,
        "kind": evidence.kind,
        "verified": evidence.verified,
        "verification_method": evidence.verification_method,
        "quote_sha256": evidence.quote_sha256,
        "chunk_id": evidence.chunk_id,
        "chunk_sha256": chunk.text_sha256 if chunk else None,
        "page_sha256": page_record.text_sha256 if page_record else None,
        "quote_text": excerpt,
        "excerpt_suppressed_reason": suppression,
        "source": {
            "source_key": source.source_key,
            "title": source.title,
            "authors": source.authors or [],
            "publisher": source.publisher,
            "year": source.year,
            "edition": source.edition,
            "url": source.url,
            "domain": source.domain,
            "license_name": source.license_name,
            "license_url": source.license_url,
            "commercial_use_allowed": source.commercial_use_allowed,
            "verification_status": source.verification_status,
            "ingestion_status": source.ingestion_status,
        },
        "version": {
            "version_id": version.id,
            "version_label": version.version_label,
            "content_sha256": version.content_sha256,
            "is_current": version.is_current,
        },
        "locator": {
            "page": evidence.page,
            "section": evidence.section,
            "heading": evidence.heading,
            "char_start": evidence.char_start,
            "char_end": evidence.char_end,
        },
        "url": evidence.url,
        "stale_version": not version.is_current,
        "warning": (
            "This evidence refers to a superseded source version. Re-verify it "
            "against the current version before relying on it."
            if not version.is_current
            else None
        ),
    }
