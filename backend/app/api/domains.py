"""Academic domain API: catalog and honest coverage reporting.

Endpoints let Task 2 discover available domains and their verified content
coverage. Coverage is computed from the verified academic source registry and
authored concept content, so incomplete domains are surfaced honestly.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db_session, get_current_user
from app.models.course import User
from app.models.adaptive_learning import AcademicDomain
from app.schemas.domain import (
    DomainCoverage,
    DomainList,
    DomainDetail,
    SubjectRead,
    ConceptRead,
)
from app.services import domain_service

router = APIRouter(prefix="/domains", tags=["domains"])


@router.get("", response_model=DomainList, summary="List all academic domains with coverage.")
def list_domains(
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
):
    domain_service.seed_domain_catalog(db)
    coverage = domain_service.domain_coverage(db)
    return DomainList(
        domains=[DomainCoverage(**c.__dict__) for c in coverage],
        total=len(coverage),
    )


@router.get("/{domain_key}", response_model=DomainDetail, summary="Get one domain and its coverage.")
def get_domain_detail(
    domain_key: str,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
):
    domain_service.seed_domain_catalog(db)
    domain = domain_service.get_domain(db, domain_key)
    if domain is None:
        raise HTTPException(status_code=404, detail="Domain not found")
    coverage = domain_service.domain_coverage(db)
    entry = next((c for c in coverage if c.key == domain_key), None)
    if entry is None:
        raise HTTPException(status_code=404, detail="Domain not found")
    return DomainDetail(**entry.__dict__)


@router.get("/{domain_key}/subjects", response_model=List[SubjectRead], summary="List subjects within a domain.")
def list_domain_subjects(
    domain_key: str,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
):
    domain_service.seed_domain_catalog(db)
    domain = domain_service.get_domain(db, domain_key)
    if domain is None:
        raise HTTPException(status_code=404, detail="Domain not found")
    subjects = domain_service.list_subjects(db, domain.id)
    return [
        SubjectRead(
            id=s.id,
            key=s.key,
            label=s.label,
            description=s.description,
            order_index=s.order_index,
            concepts=[],
        )
        for s in subjects
    ]


@router.get("/{domain_key}/concepts", response_model=List[ConceptRead], summary="List concepts within a domain with prerequisites.")
def list_domain_concepts(
    domain_key: str,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
):
    domain_service.seed_domain_catalog(db)
    domain = domain_service.get_domain(db, domain_key)
    if domain is None:
        raise HTTPException(status_code=404, detail="Domain not found")
    concepts = domain_service.list_concepts(db, domain_id=domain.id)
    ids = [c.id for c in concepts]
    prereq_map = domain_service.concept_prerequisite_map(db, ids)
    return [
        ConceptRead(
            id=c.id,
            key=c.key,
            label=c.label,
            description=c.description,
            difficulty_level=c.difficulty_level,
            order_index=c.order_index,
            prerequisites=prereq_map.get(c.id, []),
        )
        for c in concepts
    ]
