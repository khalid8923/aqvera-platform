"""Programming domain manifest: domain metadata and track catalog.

Provides the domain-specific metadata and configuration for the Programming
academic domain. Track definitions mirror the seeds registered in
``app.services.domain_service`` (``_TRACK_SEEDS``) so the manifest reflects the
real seeded catalog rather than fabricated demo data.

This module is importable in isolation (standard library only) so it can be
unit-tested without pulling in the full ``app.tools.domains`` package, which is
currently blocked by a pre-existing broken import in ``domains/biology.py``
(unrelated to Programming).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class ProgrammingTrack:
    """One Programming track (specialization) within the Programming domain."""

    key: str
    label: str
    description: Optional[str]
    order_index: int
    is_active: bool
    status: str
    difficulty_level: Optional[str]
    estimated_hours: Optional[float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "description": self.description,
            "order_index": self.order_index,
            "is_active": self.is_active,
            "status": self.status,
            "difficulty_level": self.difficulty_level,
            "estimated_hours": self.estimated_hours,
        }


# Domain metadata mirrors app.services.domain_service._DOMAIN_SEEDS entry for
# the programming domain.
PROGRAMMING_DOMAIN: dict[str, Any] = {
    "key": "programming",
    "label": "Programming & Computer Science",
    "description": (
        "Foundations of computing, programming languages, algorithms, "
        "data structures, software engineering, and systems development."
    ),
}

# Track definitions mirror app.services.domain_service._TRACK_SEEDS for the
# programming domain. These are the real seeded catalog entries (seven tracks),
# not demo data. ``order_index`` values match the seeding order.
PROGRAMMING_TRACKS: list[ProgrammingTrack] = [
    ProgrammingTrack(
        key="computer-science-fundamentals",
        label="Computer Science Fundamentals",
        description="Foundations of computing: algorithms, data structures, and computational thinking.",
        order_index=1,
        is_active=True,
        status="published",
        difficulty_level="beginner",
        estimated_hours=120.0,
    ),
    ProgrammingTrack(
        key="web-frontend-development",
        label="Frontend Development",
        description="Building user interfaces with HTML, CSS, JavaScript, and modern frameworks.",
        order_index=2,
        is_active=True,
        status="published",
        difficulty_level="beginner",
        estimated_hours=100.0,
    ),
    ProgrammingTrack(
        key="web-backend-development",
        label="Backend Development",
        description="Server-side development: APIs, databases, authentication, and deployment.",
        order_index=3,
        is_active=True,
        status="published",
        difficulty_level="intermediate",
        estimated_hours=120.0,
    ),
    ProgrammingTrack(
        key="database-systems",
        label="Database Systems",
        description="Relational and NoSQL databases: design, querying, optimization, and administration.",
        order_index=4,
        is_active=True,
        status="published",
        difficulty_level="intermediate",
        estimated_hours=80.0,
    ),
    ProgrammingTrack(
        key="android-development",
        label="Android Development",
        description="Native Android application development with Kotlin and the Android SDK.",
        order_index=5,
        is_active=True,
        status="published",
        difficulty_level="intermediate",
        estimated_hours=100.0,
    ),
    ProgrammingTrack(
        key="ios-development",
        label="iOS Development",
        description="Native iOS application development with Swift and SwiftUI.",
        order_index=6,
        is_active=True,
        status="published",
        difficulty_level="intermediate",
        estimated_hours=100.0,
    ),
    ProgrammingTrack(
        key="cross-platform-mobile-development",
        label="Cross-Platform Mobile Development",
        description="Mobile applications for multiple platforms with Flutter and related tools.",
        order_index=7,
        is_active=True,
        status="published",
        difficulty_level="intermediate",
        estimated_hours=110.0,
    ),
]

_TRACK_KEYS = {track.key for track in PROGRAMMING_TRACKS}


@dataclass(frozen=True)
class ProgrammingDomainManifest:
    """Programming domain manifest with honest coverage status."""

    domain_key: str
    domain_label: str
    domain_slug: str
    description: str
    module_version: str
    levels: list[str]
    tracks: list[ProgrammingTrack]
    feature_ids: list[str]
    content_available: bool
    is_complete: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain_key": self.domain_key,
            "domain_label": self.domain_label,
            "domain_slug": self.domain_slug,
            "description": self.description,
            "module_version": self.module_version,
            "levels": list(self.levels),
            "tracks": [track.to_dict() for track in self.tracks],
            "feature_ids": list(self.feature_ids),
            "content_available": self.content_available,
            "is_complete": self.is_complete,
        }


def get_manifest() -> ProgrammingDomainManifest:
    """Return the Programming domain manifest.

    Coverage is reported honestly: no verified academic sources or authored
    concept content have been ingested for Programming yet, so
    ``content_available`` and ``is_complete`` are ``False``. This matches the
    frontend contract at
    frontend/src/app/learn/[domain]/workspace/programming/__hooks__/useProgrammingCatalog.ts.
    """
    return ProgrammingDomainManifest(
        domain_key=PROGRAMMING_DOMAIN["key"],
        domain_label=PROGRAMMING_DOMAIN["label"],
        domain_slug=PROGRAMMING_DOMAIN["key"],
        description=PROGRAMMING_DOMAIN["description"],
        module_version="1.0.0",
        levels=["beginner", "intermediate", "advanced"],
        tracks=list(PROGRAMMING_TRACKS),
        feature_ids=[],
        content_available=False,
        is_complete=False,
    )


def track_keys() -> set[str]:
    """Return the set of known Programming track keys."""
    return set(_TRACK_KEYS)
