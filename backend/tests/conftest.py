"""Session-scoped test fixtures: seed common test users and minimal academic data.

Several tests use fixed (non-UUID) email addresses and expect those accounts to
already exist. Without a shared database seed, those tests fail when the
database is created fresh. This fixture creates them once per test session.

Also seeds a minimal ingested academic source (Crowell Mechanics) so that
academic knowledge verification tests can run without the full PDF ingestion
pipeline.
"""

import hashlib
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.db.session import SessionLocal
from app.models.academic import (
    AcademicSource,
    AcademicSourceVersion,
    SourceChunk,
    SourcePage,
)
from app.services import academic_registry

# CROWELL_QUOTE matches the constant in tests/test_academic_knowledge.py.
CROWELL_QUOTE = "Physics is all about the conscious understanding of motion"

# Fixed (non-UUID) emails used across test files, with strong passwords that
# satisfy the backend password-strength validation.
_COMMON_USERS = [
    ("secy@example.com", "Secret123!", "Security User"),
    ("coursetest@example.com", "Secret123!", "Course Test User"),
    ("logfresh@example.com", "Secret123!", "Login Fresh User"),
    ("dup2@example.com", "Secret123!", "Dup User"),
    ("log2fresh@example.com", "Secret123!", "Log2 Fresh User"),
]


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@pytest.fixture(scope="session", autouse=True)
def seed_test_data():
    """Create common test users and minimal ingested academic data once per session."""
    # --- Common users ---
    client = TestClient(app)
    for email, password, full_name in _COMMON_USERS:
        client.post(
            "/auth/register",
            json={"email": email, "password": password, "full_name": full_name},
        )
        # Registration may return 400 if the user already exists from a prior
        # test-session run against the same database; that is fine.

    # --- Minimal ingested academic data ---
    db: Session = SessionLocal()
    try:
        source = (
            db.query(AcademicSource)
            .filter(AcademicSource.source_key == "crowell-mechanics")
            .first()
        )
        if source is not None:
            source.ingestion_status = academic_registry.INGESTED
            db.add(source)

            # Avoid duplicate seeding if the fixture runs twice against the
            # same database.
            existing_version = (
                db.query(AcademicSourceVersion)
                .filter(
                    AcademicSourceVersion.source_id == source.id,
                    AcademicSourceVersion.version_label == "test-seed-v1",
                )
                .first()
            )
            if existing_version is None:
                version = AcademicSourceVersion(
                    source_id=source.id,
                    version_label="test-seed-v1",
                    content_sha256=_sha256(CROWELL_QUOTE),
                    page_count=1,
                    extraction_status="extracted",
                    is_current=True,
                )
                db.add(version)
                db.flush()

                page_text = (" " * 1029) + CROWELL_QUOTE + (" " * 40)
                page = SourcePage(
                    source_id=source.id,
                    version_id=version.id,
                    page_number=59,
                    text=page_text,
                    text_sha256=_sha256(page_text),
                    char_count=len(page_text),
                    extraction_status="extracted",
                )
                db.add(page)
                db.flush()

                chunk = SourceChunk(
                    source_id=source.id,
                    version_id=version.id,
                    chunk_index=0,
                    text=CROWELL_QUOTE,
                    char_start=1029,
                    char_end=1087,
                    page=59,
                    text_sha256=_sha256(CROWELL_QUOTE),
                    word_count=len(CROWELL_QUOTE.split()),
                )
                db.add(chunk)

            db.commit()
    finally:
        db.close()
