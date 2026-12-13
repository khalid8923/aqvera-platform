"""Domain catalog and coverage reporting for the universal adaptive learning engine.

The domain catalog lists every academic field AQVERA can support. Coverage is
computed from the verified academic source registry and authored concept
content, so a domain is never presented as complete when it lacks verified
material.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.academic import AcademicSource, SourceChunk
from app.models.adaptive_learning import (
    AcademicDomain,
    Subject,
    Concept,
    ConceptPrerequisite,
)
from app.services import academic_registry


@dataclass(frozen=True)
class DomainSeed:
    key: str
    label: str
    description: Optional[str]


_DOMAIN_SEEDS: list[DomainSeed] = [
    DomainSeed(
        key="mathematics",
        label="Mathematics",
        description="Foundations, algebra, calculus, and mathematical reasoning.",
    ),
    DomainSeed(
        key="physics",
        label="Physics",
        description="Classical mechanics, waves, thermodynamics, electricity, optics, and modern physics.",
    ),
    DomainSeed(
        key="chemistry",
        label="Chemistry",
        description="Atomic structure, bonding, reactions, and thermochemistry.",
    ),
    DomainSeed(
        key="biology",
        label="Biology",
        description="Cell biology, genetics, evolution, and ecology.",
    ),
    DomainSeed(
        key="programming",
        label="Programming",
        description="Software construction, algorithms, and programming languages.",
    ),
    DomainSeed(
        key="probability_statistics",
        label="Probability & Statistics",
        description="Descriptive statistics, probability, inference, and regression.",
    ),
    DomainSeed(
        key="engineering",
        label="Engineering & Applied Technology",
        description="Statics, thermodynamics, and engineering principles.",
    ),
    DomainSeed(
        key="economics_business_finance",
        label="Economics, Business & Finance",
        description="Microeconomics, macroeconomics, markets, and finance.",
    ),
    DomainSeed(
        key="earth_environmental_sciences",
        label="Earth & Environmental Sciences",
        description="Geology, ecosystems, climate, and earth systems.",
    ),
    DomainSeed(
        key="linguistics_language_sciences",
        label="Linguistics & Language Sciences",
        description="Phonetics, phonology, syntax, semantics, and language acquisition.",
    ),
    DomainSeed(
        key="ai_systems",
        label="AI Systems",
        description="AI engineering: foundation models, LLMs, RAG, agents, multimodal AI, and AI application deployment.",
    ),
]


_DOMAIN_LABELS = {seed.key: seed.label for seed in _DOMAIN_SEEDS}


def seed_domain_catalog(db: Session) -> dict[str, int]:
    """Create missing domain catalog entries without overwriting existing ones.

    Idempotent: existing rows are never modified. Returns created/existing counts.
    """
    created = 0
    existing = 0
    for seed in _DOMAIN_SEEDS:
        current = (
            db.query(AcademicDomain)
            .filter(AcademicDomain.key == seed.key)
            .first()
        )
        if current is not None:
            existing += 1
            continue
        db.add(
            AcademicDomain(
                key=seed.key,
                label=seed.label,
                description=seed.description,
                is_active=True,
                order_index=created,
            )
        )
        created += 1
    db.commit()
    return {"created": created, "existing": existing, "total": len(_DOMAIN_SEEDS)}


def domain_labels() -> dict[str, str]:
    return dict(_DOMAIN_LABELS)


@dataclass
class DomainCoverage:
    key: str
    label: str
    description: Optional[str]
    is_active: bool
    verified_sources: int
    ingested_sources: int
    total_chunks: int
    total_concepts: int
    is_complete: bool


def domain_coverage(db: Session) -> list[DomainCoverage]:
    """Report honest coverage for every domain.

    A domain is complete only when it has at least one verified, ingested
    source with extractable chunks and authored concept content.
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
                AcademicSource.verification_status == academic_registry.VERIFIED
            ).label("verified"),
            func.count(AcademicSource.id).filter(
                AcademicSource.ingestion_status.in_(
                    [academic_registry.INGESTED, academic_registry.PARTIAL]
                )
            ).label("ingested"),
        )
        .group_by(AcademicSource.domain)
        .all()
    )
    source_by_domain = {row.domain: row for row in source_rows}

    # Chunks per domain (via sources).
    chunk_rows = (
        db.query(AcademicSource.domain, func.count(SourceChunk.id).label("chunks"))
        .join(SourceChunk, SourceChunk.source_id == AcademicSource.id, isouter=True)
        .group_by(AcademicSource.domain)
        .all()
    )
    chunk_by_domain = {row.domain: row.chunks for row in chunk_rows}

    # Concepts per domain.
    concept_rows = (
        db.query(AcademicDomain.key, func.count(Concept.id).label("concepts"))
        .join(Subject, Subject.domain_id == AcademicDomain.id, isouter=True)
        .join(Concept, Concept.subject_id == Subject.id, isouter=True)
        .filter(Concept.is_active.is_(True))
        .group_by(AcademicDomain.key)
        .all()
    )
    concept_by_domain = {row.key: row.concepts for row in concept_rows}

    coverage: list[DomainCoverage] = []
    for domain in domains:
        src = source_by_domain.get(domain.key)
        verified = src.verified if src else 0
        ingested = src.ingested if src else 0
        chunks = chunk_by_domain.get(domain.key, 0)
        concepts = concept_by_domain.get(domain.key, 0)
        is_complete = verified >= 1 and ingested >= 1 and chunks > 0 and concepts > 0
        coverage.append(
            DomainCoverage(
                key=domain.key,
                label=domain.label,
                description=domain.description,
                is_active=domain.is_active,
                verified_sources=verified,
                ingested_sources=ingested,
                total_chunks=chunks,
                total_concepts=concepts,
                is_complete=is_complete,
            )
        )
    return coverage


def get_domain(db: Session, key: str) -> Optional[AcademicDomain]:
    return db.query(AcademicDomain).filter(AcademicDomain.key == key).first()


def list_subjects(db: Session, domain_id: int) -> list[Subject]:
    return (
        db.query(Subject)
        .filter(Subject.domain_id == domain_id, Subject.is_active.is_(True))
        .order_by(Subject.order_index.asc(), Subject.key.asc())
        .all()
    )


def list_concepts(
    db: Session,
    subject_id: Optional[int] = None,
    domain_id: Optional[int] = None,
) -> list[Concept]:
    query = db.query(Concept).filter(Concept.is_active.is_(True))
    if subject_id is not None:
        query = query.filter(Concept.subject_id == subject_id)
    if domain_id is not None:
        query = query.join(Subject, Concept.subject_id == Subject.id).filter(
            Subject.domain_id == domain_id
        )
    return query.order_by(Concept.subject_id.asc(), Concept.order_index.asc()).all()


def concept_prerequisite_map(db: Session, concept_ids: list[int]) -> dict[int, list[dict]]:
    """Return prerequisite descriptions for the given concepts."""
    if not concept_ids:
        return {}
    rows = (
        db.query(ConceptPrerequisite)
        .filter(ConceptPrerequisite.concept_id.in_(concept_ids))
        .all()
    )
    result: dict[int, list[dict]] = {cid: [] for cid in concept_ids}
    for row in rows:
        prereq = (
            db.query(Concept).filter(Concept.id == row.prerequisite_concept_id).first()
        )
        result.setdefault(row.concept_id, []).append(
            {
                "prerequisite_concept_id": row.prerequisite_concept_id,
                "prerequisite_key": prereq.key if prereq else None,
                "prerequisite_label": prereq.label if prereq else None,
                "requirement_type": row.requirement_type,
            }
        )
    return result

