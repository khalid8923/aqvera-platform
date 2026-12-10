#!/usr/bin/env python3
"""Ingest the verified Physics 101 pilot source and link existing lessons.

Run from the backend directory:

    .venv/Scripts/python.exe scripts/ingest_physics_pilot.py

The script never creates a course or changes curriculum. It only links the
existing Physics 101 lessons to page ranges of the verified Crowell Mechanics
source and prints deterministic evidence checks.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("DATABASE_URL", f"sqlite:///{BACKEND_DIR / 'aqvera.db'}")

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.academic import CourseSourceLink
from app.models.course import Course, Lesson
from app.models.study import Topic
from app.services import (
    academic_evidence,
    academic_ingestion,
    academic_registry,
    academic_retrieval,
)

SOURCE_KEY = "crowell-mechanics"
PDF_PATH = BACKEND_DIR / "data" / "sources" / "crowell-mechanics.pdf"

LESSON_PAGE_LINKS = {
    "Position, Displacement, and Average Velocity": [
        (63, 68, "\u00a72.2-2.3 describing distance and time; graphs of motion; velocity"),
    ],
    "Instantaneous Velocity and Acceleration": [
        (67, 68, "\u00a72.3 graphs of motion; changing velocity"),
        (103, 116, "\u00a73.1-3.5 acceleration and constant-acceleration results"),
    ],
    "Free Fall and Projectile Motion": [
        (103, 116, "\u00a73.1-3.5 free fall and acceleration"),
    ],
    "Relative Velocity and Reference Frames": [
        (72, 74, "\u00a72.5 addition of velocities and relative motion"),
    ],
    "Vectors: Magnitude, Direction, and Components": [
        (72, 74, "\u00a72.5 vector addition of velocities (partial coverage only)"),
    ],
}


def _print_header(text: str) -> None:
    print(f"\n=== {text} ===")


def main() -> int:
    if not PDF_PATH.exists():
        print(f"Missing source file: {PDF_PATH}")
        return 1

    db: Session = SessionLocal()
    try:
        _print_header("Registry")
        counts = academic_registry.seed_registry(db)
        print(counts)

        source = academic_registry.get_source(db, SOURCE_KEY)
        if source is None:
            print("Crowell Mechanics source record was not created.")
            return 1

        _print_header("Ingestion")
        result = academic_ingestion.ingest_pdf(
            db,
            source=source,
            path=str(PDF_PATH),
            version_label="rev. November 5, 2019",
        )
        source.file_reference = str(PDF_PATH.relative_to(REPO_ROOT))
        source.content_sha256 = result.status and source.content_sha256
        db.commit()
        print(
            f"version={result.version_id} pages={result.pages_total} "
            f"extracted={result.pages_extracted} empty={result.pages_empty} "
            f"chunks={result.chunks_created} status={result.status} "
            f"reused={result.reused}"
        )
        for warning in result.warnings[:5]:
            print(f"  warning: {warning}")

        _print_header("Lesson links")
        course = (
            db.query(Course)
            .filter(Course.course_code == "PHYS 101")
            .first()
        )
        if course is None:
            print("Physics 101 course not found; no lesson links were created.")
            return 2

        lessons = (
            db.query(Lesson)
            .join(Topic, Lesson.topic_id == Topic.id)
            .filter(Topic.course_id == course.id)
            .order_by(Lesson.id.asc())
            .all()
        )
        linked = 0
        for lesson in lessons:
            ranges = LESSON_PAGE_LINKS.get(lesson.title)
            if not ranges:
                print(f"  skipped (no verified coverage): {lesson.title}")
                continue
            (
                db.query(CourseSourceLink)
                .filter(
                    CourseSourceLink.course_id == course.id,
                    CourseSourceLink.lesson_id == lesson.id,
                    CourseSourceLink.source_id == source.id,
                )
                .delete(synchronize_session=False)
            )
            for start, end, label in ranges:
                db.add(
                    CourseSourceLink(
                        course_id=course.id,
                        lesson_id=lesson.id,
                        topic_id=lesson.topic_id,
                        source_id=source.id,
                        topic_label=label,
                        page_start=start,
                        page_end=end,
                    )
                )
                linked += 1
            print(f"  linked: {lesson.title} -> {ranges}")
        db.commit()
        print(f"course_id={course.id} links={linked}")

        _print_header("Deterministic retrieval")
        lesson = next(
            (item for item in lessons if item.title == "Position, Displacement, and Average Velocity"),
            lessons[0] if lessons else None,
        )
        if lesson is None:
            print("No lessons available for retrieval check.")
            return 3
        retrieval = asyncio.run(
            academic_retrieval.retrieve_academic_evidence(
                db,
                query="What is average velocity and how is it different from average speed?",
                course_id=course.id,
                lesson_id=lesson.id,
                top_k=4,
            )
        )
        print(
            f"method={retrieval.method} hits={len(retrieval.hits)} "
            f"tokens={retrieval.retrieval_tokens} abstained={retrieval.abstained}"
        )
        for hit in retrieval.hits:
            print(
                f"  p.{hit.chunk.page} score={hit.score:.3f} "
                f"section={hit.chunk.section!r} source={hit.source.source_key}"
            )

        _print_header("Quote verification")
        quote = "Physics is all about the conscious understanding of motion"
        verification = academic_evidence.verify_quote(
            db,
            source_key=SOURCE_KEY,
            quote=quote,
        )
        print(
            f"verified={verification.verified} method={verification.method} "
            f"page={verification.page} offsets={verification.char_start}-{verification.char_end}"
        )
        print(f"stored: {verification.quote_text}")
        if verification.evidence is not None:
            payload = academic_evidence.evidence_payload(db, verification.evidence.id)
            print(f"evidence_id={payload['evidence_id']} url={payload['url']}")
            print(f"excerpt: {payload['quote_text'][:300]}")

        try:
            academic_evidence.verify_quote(
                db,
                source_key=SOURCE_KEY,
                quote="Gravity is caused by the curvature of the moon in 1842",
            )
            print("UNEXPECTED: fabricated quote was accepted")
            return 4
        except academic_evidence.QuoteVerificationError as exc:
            print(f"fabricated quote rejected: {exc.reason}")

        _print_header("Registry summary")
        summary = academic_registry.registry_summary(db)
        print(summary)
        print("\nPilot ingestion complete.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
