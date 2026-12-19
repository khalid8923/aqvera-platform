"""Personalized learning path API.

Generate, retrieve, and advance through a student's learning path. Every step
carries a traceable rationale tied to diagnostic results or observed performance.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_db_session, get_current_user
from app.models.course import User
from app.models.adaptive_learning import (
    LearningPath,
    LearningPathStep,
    StudentConceptMastery,
    Concept,
    AcademicDomain,
)
from app.schemas.learning_path import (
    LearningPathGenerateRequest,
    LearningPathResponse,
    StepOutcomeRequest,
    StepOutcomeResponse,
    ConceptMasteryResponse,
    PathStepResponse,
)
from app.services.learning_path_service import (
    generate_learning_path,
    get_learning_path,
    get_next_step,
    record_step_outcome,
)
from app.services.domain_service import get_domain, list_concepts

router = APIRouter(prefix="/learning-paths", tags=["learning-paths"])


@router.post("", response_model=LearningPathResponse, status_code=201, summary="Generate a personalized learning path for a domain.")
def generate_path(
    request: LearningPathGenerateRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    try:
        return generate_learning_path(
            db, current_user, request.domain_key, diagnostic_result_id=request.diagnostic_result_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/concept-mastery", response_model=List[ConceptMasteryResponse], summary="List the student's concept mastery for a domain.")
def concept_mastery(
    domain_key: Optional[str] = None,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    query = db.query(StudentConceptMastery).filter(StudentConceptMastery.user_id == current_user.id)
    if domain_key is not None:
        domain = get_domain(db, domain_key)
        if domain is None:
            raise HTTPException(status_code=404, detail="Domain not found")
        concept_ids = [c.id for c in list_concepts(db, domain_id=domain.id)]
        if concept_ids:
            query = query.filter(StudentConceptMastery.concept_id.in_(concept_ids))
        else:
            query = query.filter(False)
    rows = query.all()
    concept_by_id = {c.id: c for c in db.query(Concept).all()}
    out = []
    for row in rows:
        concept = concept_by_id.get(row.concept_id)
        out.append(
            ConceptMasteryResponse(
                concept_key=concept.key if concept else "",
                concept_label=concept.label if concept else "",
                difficulty_level=concept.difficulty_level if concept else "",
                estimated_mastery=row.estimated_mastery,
                confidence=row.confidence,
                evidence_count=row.evidence_count,
                mastery_state=row.mastery_state,
            )
        )
    return out


@router.get("/{path_id}", response_model=LearningPathResponse, summary="Get a learning path and its steps.")
def get_path(
    path_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    path = get_learning_path(db, path_id, current_user)
    if path is None:
        raise HTTPException(status_code=404, detail="Learning path not found")
    return path


@router.get("/{path_id}/next-step", response_model=Optional[PathStepResponse], summary="Get the next pending step in a learning path.")
def next_step(
    path_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    path = (
        db.query(LearningPath).filter(LearningPath.id == path_id, LearningPath.user_id == current_user.id).first()
    )
    if path is None:
        raise HTTPException(status_code=404, detail="Learning path not found")
    return get_next_step(db, path_id, current_user)


@router.post("/{path_id}/steps/{step_id}/outcome", response_model=StepOutcomeResponse, summary="Record the outcome of a learning-path step.")
def record_outcome(
    path_id: int,
    step_id: int,
    outcome: StepOutcomeRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    if outcome.path_id != path_id or outcome.step_id != step_id:
        raise HTTPException(status_code=400, detail="Path/step mismatch in request body")
    try:
        return record_step_outcome(db, path_id, current_user, step_id, mastered=outcome.mastered, score=outcome.score)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
