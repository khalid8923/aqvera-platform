"""Page-preserving ingestion for verified academic sources.

The ingestion pipeline deliberately keeps every extracted page intact and
stores chunks as exact substrings of that page. It never invents text, never
merges pages, and never marks a source verified. Scanned pages with no text
layer are reported for human verification instead of being silently skipped.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.academic import (
    AcademicSource,
    AcademicSourceVersion,
    SourceChunk,
    SourceIngestionRun,
    SourcePage,
)
from app.services import academic_registry

MAX_CHUNK_CHARS = 1800
MIN_CHUNK_CHARS = 220
CHUNK_OVERLAP_CHARS = 220

_CHAPTER_RE = re.compile(r"^\s*Chapter\s+(\d+)\s*$", re.IGNORECASE)
_SECTION_RE = re.compile(r"^\s*(\d+(?:\.\d+){1,3})\s+([A-Z][^\n]{2,140})\s*$")
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass
class IngestionResult:
    version_id: int
    pages_total: int
    pages_extracted: int
    pages_empty: int
    chunks_created: int
    status: str
    warnings: list[str] = field(default_factory=list)
    reused: bool = False


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extract_pdf_pages(path: str) -> tuple[list[str], str, dict]:
    """Extract text page by page with pypdf, preserving page boundaries."""
    from pypdf import PdfReader

    reader = PdfReader(path)
    pages: list[str] = []
    failures: list[str] = []
    for index, page in enumerate(reader.pages):
        try:
            pages.append(page.extract_text() or "")
        except Exception as exc:  # noqa: BLE001 - recorded as a page warning
            failures.append(f"page {index + 1}: extraction error: {exc}")
            pages.append("")
    metadata = {
        "metadata": dict(reader.metadata or {}),
        "page_failures": failures,
    }
    return pages, sha256_file(path), metadata


def ingest_pdf(
    db: Session,
    *,
    source: AcademicSource,
    path: str,
    version_label: Optional[str] = None,
    max_pages: Optional[int] = None,
) -> IngestionResult:
    pages, content_sha256, metadata = extract_pdf_pages(path)
    warnings = list(metadata.get("page_failures", []))
    if max_pages is not None:
        pages = pages[:max_pages]
    result = ingest_pages(
        db,
        source=source,
        pages=pages,
        content_sha256=content_sha256,
        version_label=version_label or (source.edition or "ingested"),
        extraction_method="pypdf",
        file_path=path,
        extra_warnings=warnings,
    )
    return result


def ingest_pages(
    db: Session,
    *,
    source: AcademicSource,
    pages: list[str],
    content_sha256: Optional[str] = None,
    version_label: Optional[str] = None,
    extraction_method: str = "provided_text",
    file_path: Optional[str] = None,
    extra_warnings: Optional[list[str]] = None,
) -> IngestionResult:
    """Store pages and page-preserving chunks for one source version."""
    content_sha256 = content_sha256 or sha256_text("\n\f\n".join(pages))
    existing = (
        db.query(AcademicSourceVersion)
        .filter(
            AcademicSourceVersion.source_id == source.id,
            AcademicSourceVersion.content_sha256 == content_sha256,
        )
        .first()
    )
    if existing is not None:
        chunk_count = (
            db.query(SourceChunk)
            .filter(SourceChunk.version_id == existing.id)
            .count()
        )
        if chunk_count:
            source.ingestion_status = (
                academic_registry.INGESTED
                if existing.extraction_status in ("completed", "completed_with_empty_pages")
                else existing.extraction_status
            )
            db.commit()
            return IngestionResult(
                version_id=existing.id,
                pages_total=existing.page_count,
                pages_extracted=existing.page_count,
                pages_empty=0,
                chunks_created=chunk_count,
                status=existing.extraction_status,
                warnings=["Version already ingested; reused immutable content."],
                reused=True,
            )

    run = SourceIngestionRun(
        source_id=source.id,
        status="running",
        pages_total=len(pages),
        warnings=list(extra_warnings or []),
    )
    db.add(run)
    db.flush()

    try:
        _mark_previous_versions_stale(db, source.id)
        version = AcademicSourceVersion(
            source_id=source.id,
            version_label=version_label or (source.edition or "ingested"),
            file_path=file_path or source.file_reference,
            content_sha256=content_sha256,
            page_count=len(pages),
            extraction_method=extraction_method,
            extraction_status="pending",
            is_current=True,
        )
        db.add(version)
        db.flush()

        chapter = None
        section = None
        heading = None
        pages_extracted = 0
        pages_empty = 0
        chunk_index = 0
        warnings = list(extra_warnings or [])

        for page_index, text in enumerate(pages, start=1):
            clean = text or ""
            chapter, section, heading = _detect_heading(clean, chapter, section, heading)
            requires_verification = _looks_like_ocr_artifact(clean)
            page_record = SourcePage(
                source_id=source.id,
                version_id=version.id,
                page_number=page_index,
                text=clean,
                text_sha256=sha256_text(clean),
                char_count=len(clean),
                extraction_method=extraction_method,
                extraction_status=(
                    "empty" if not clean.strip() else
                    "extracted_needs_review" if requires_verification else
                    "extracted"
                ),
                requires_human_verification=requires_verification,
            )
            db.add(page_record)
            if clean.strip():
                pages_extracted += 1
            else:
                pages_empty += 1
                if len(warnings) < 25:
                    warnings.append(f"page {page_index}: no extractable text")

            for chunk in _chunk_page(
                clean,
                page_number=page_index,
                section=section,
                heading=heading,
                chunk_start_index=chunk_index,
                extraction_method=extraction_method,
                requires_human_verification=requires_verification,
            ):
                db.add(SourceChunk(source_id=source.id, version_id=version.id, **chunk))
                chunk_index += 1

        empty_ratio = pages_empty / max(1, len(pages))
        if pages_extracted == 0:
            status = academic_registry.NEEDS_OCR
            warnings.append(
                "No text layer was extracted. The source requires OCR and human verification."
            )
        elif empty_ratio >= 0.2:
            status = "completed_with_empty_pages"
        else:
            status = "completed"

        version.extraction_status = status
        version.page_count = len(pages)
        if status == "completed":
            version.verified_at = datetime.now(timezone.utc)
        source.ingestion_status = (
            academic_registry.INGESTED
            if status == "completed"
            else academic_registry.PARTIAL
            if status == "completed_with_empty_pages"
            else academic_registry.NEEDS_OCR
        )
        source.file_reference = file_path or source.file_reference
        source.content_sha256 = content_sha256
        if source.last_verified_at is None and source.verification_status == academic_registry.VERIFIED:
            source.last_verified_at = datetime.now(timezone.utc)

        run.version_id = version.id
        run.status = status
        run.pages_extracted = pages_extracted
        run.pages_empty = pages_empty
        run.chunks_created = chunk_index
        run.warnings = warnings[:50]
        run.completed_at = datetime.now(timezone.utc)
        db.commit()

        return IngestionResult(
            version_id=version.id,
            pages_total=len(pages),
            pages_extracted=pages_extracted,
            pages_empty=pages_empty,
            chunks_created=chunk_index,
            status=status,
            warnings=warnings[:50],
        )
    except Exception as exc:  # noqa: BLE001 - recorded and re-raised
        db.rollback()
        failed_run = db.get(SourceIngestionRun, run.id)
        if failed_run is not None:
            failed_run.status = "failed"
            failed_run.error = str(exc)
            failed_run.completed_at = datetime.now(timezone.utc)
        source.ingestion_status = academic_registry.INGESTION_FAILED
        db.commit()
        raise


def _mark_previous_versions_stale(db: Session, source_id: int) -> None:
    (
        db.query(AcademicSourceVersion)
        .filter(
            AcademicSourceVersion.source_id == source_id,
            AcademicSourceVersion.is_current.is_(True),
        )
        .update({AcademicSourceVersion.is_current: False}, synchronize_session=False)
    )


def _detect_heading(
    page_text: str,
    chapter: Optional[str],
    section: Optional[str],
    heading: Optional[str],
) -> tuple[Optional[str], Optional[str], Optional[str]]:
    lines = [line.strip() for line in (page_text or "").splitlines() if line.strip()]
    for index, line in enumerate(lines[:40]):
        chapter_match = _CHAPTER_RE.match(line)
        if chapter_match:
            title_parts = [line]
            for follow in lines[index + 1 : index + 4]:
                if _SECTION_RE.match(follow) or _CHAPTER_RE.match(follow):
                    break
                title_parts.append(follow)
                if len(" ".join(title_parts)) > 100:
                    break
            chapter = " ".join(title_parts)[:240]
            heading = chapter
            continue
        section_match = _SECTION_RE.match(line)
        if section_match:
            section = f"{section_match.group(1)} {section_match.group(2).strip()}"[:240]
            heading = section
    return chapter, section, heading


def _looks_like_ocr_artifact(text: str) -> bool:
    if not text:
        return False
    suspicious = text.count("\ufffd") + text.count("\x00")
    return suspicious >= 5


def _chunk_page(
    page_text: str,
    *,
    page_number: int,
    section: Optional[str],
    heading: Optional[str],
    chunk_start_index: int,
    extraction_method: str,
    requires_human_verification: bool,
) -> list[dict]:
    if not page_text.strip():
        return []

    chunks: list[dict] = []
    start = 0
    length = len(page_text)
    while start < length:
        end = min(length, start + MAX_CHUNK_CHARS)
        if end < length:
            window = page_text[start:end]
            split = max(window.rfind("\n\n"), window.rfind(". "))
            if split >= MIN_CHUNK_CHARS:
                end = start + split + (2 if window[split : split + 2] == ". " else 0)
        raw = page_text[start:end]
        leading = len(raw) - len(raw.lstrip())
        trailing = len(raw.rstrip())
        char_start = start + leading
        char_end = start + trailing
        chunk_text = page_text[char_start:char_end]
        if chunk_text.strip():
            word_count = len(_WHITESPACE_RE.findall(chunk_text.strip())) + 1
            chunks.append(
                {
                    "chunk_index": chunk_start_index + len(chunks),
                    "page": page_number,
                    "section": section,
                    "heading": heading,
                    "text": chunk_text,
                    "char_start": char_start,
                    "char_end": char_end,
                    "text_sha256": sha256_text(chunk_text),
                    "word_count": word_count,
                    "extraction_method": extraction_method,
                    "extraction_status": (
                        "extracted_needs_review"
                        if requires_human_verification
                        else "extracted"
                    ),
                    "requires_human_verification": requires_human_verification,
                }
            )
        next_start = end - CHUNK_OVERLAP_CHARS if end < length else length
        if next_start <= start:
            next_start = end
        start = next_start
        if len(chunks) >= 40:
            break
    return chunks
