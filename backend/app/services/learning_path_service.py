"""Personalized learning path engine.

Generates a learning path from a diagnostic result and revises it as the
student performs. Every recommendation carries a traceable rationale tied to
the diagnostic outcome or observed performance.
"""

from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session

from app.models.adaptive_learning import (
    AcademicDomain,
    Concept,
    ConceptPrerequisite,
    DiagnosticResult,
    LearningPath,
    LearningPathStep,
    PathRevision,
    LearningPathStatus,
    LearningPathStepType,
    StudentConceptMastery,
    Subject,
)
from app.models.student import Misconception
from app.services import diagnostic_service
from app.services.domain_service import get_domain, list_concepts

MASTERY_THRESHOLD = 0.70


@dataclass
class PathStepPayload:
    step_id: int
    concept_key: Optional[str]
    concept_label: Optional[str]
    subject_label: Optional[str]
    step_type: str
    order_index: int
    rationale: Optional[str]
    mastery_threshold: float
    status: str


@dataclass
class LearningPathPayload:
    path_id: int
    domain_key: str
    domain_label: str
    starting_level: str
    status: str
    title: str
    description: Optional[str]
    steps: list[PathStepPayload]
    prerequisite_gaps: list[str]
    mastery_requirement: float


def _topological_order(
    concepts: list[Concept],
    prereq_map: dict[int, list[Concept]],
) -> list[Concept]:
    """Return concepts ordered so prerequisites come before dependents."""
    by_id = {c.id: c for c in concepts}
    visited: set[int] = set()
    temp: set[int] = set()
    order: list[Concept] = []

    def visit(cid: int) -> None:
        if cid in visited:
            return
        if cid in temp:
            return  # cycle guard; keep stable order
        temp.add(cid)
        for p in prereq_map.get(cid, []):
            if p.id in by_id:
                visit(p.id)
        temp.discard(cid)
        visited.add(cid)
        order.append(by_id[cid])

    for c in sorted(concepts, key=lambda x: x.order_index):
        visit(c.id)
    return order


def _concept_states_for_user(
    db: Session, user_id: int, concept_ids: list[int]
) -> dict[int, StudentConceptMastery]:
    if not concept_ids:
        return {}
    rows = (
        db.query(StudentConceptMastery)
        .filter(
            StudentConceptMastery.user_id == user_id,
            StudentConceptMastery.concept_id.in_(concept_ids),
        )
        .all()
    )
    return {r.concept_id: r for r in rows}


def _prerequisite_concept_map(
    db: Session, concepts: list[Concept]
) -> dict[int, list[Concept]]:
    """concept_id -> list of required prerequisite Concept objects."""
    concept_ids = [c.id for c in concepts]
    if not concept_ids:
        return {}
    rows = (
        db.query(ConceptPrerequisite)
        .filter(
            ConceptPrerequisite.concept_id.in_(concept_ids),
            ConceptPrerequisite.requirement_type == "required",
        )
        .all()
    )
    concept_by_id = {c.id: c for c in concepts}
    result: dict[int, list[Concept]] = {c.id: [] for c in concepts}
    for row in rows:
        prereq = concept_by_id.get(row.prerequisite_concept_id)
        if prereq is not None:
            result.setdefault(row.concept_id, []).append(prereq)
    return result


def generate_learning_path(
    db: Session,
    user,
    domain_key: str,
    *,
    diagnostic_result_id: Optional[int] = None,
) -> LearningPathPayload:
    """Generate (or regenerate) a personalized learning path for a domain."""
    domain = get_domain(db, domain_key)
    if domain is None:
        raise ValueError(f"Unknown domain: {domain_key}")

    concepts = list_concepts(db, domain_id=domain.id)
    if not concepts:
        raise ValueError(
            f"The domain '{domain.label}' has no authored concept content, so "
            "no learning path can be generated."
        )

    prereq_map = _prerequisite_concept_map(db, concepts)
    concept_by_id = {c.id: c for c in concepts}

    result = None
    if diagnostic_result_id is not None:
        result = (
            db.query(DiagnosticResult).filter(DiagnosticResult.id == diagnostic_result_id).first()
        )
    if result is None:
        # Latest completed diagnostic for this user/domain.
        result = (
            db.query(DiagnosticResult)
            .filter(
                DiagnosticResult.user_id == user.id,
                DiagnosticResult.domain_id == domain.id,
            )
            .order_by(DiagnosticResult.created_at.desc())
            .first()
        )
    if result is None:
        raise ValueError(
            "No completed diagnostic result for this domain. Start a diagnostic first."
        )

    starting_level = result.level
    missing_prereqs = list(result.missing_prerequisites or [])
    strengths = list(result.strengths or [])
    weaknesses = list(result.weaknesses or [])
    concept_levels = result.concept_levels or {}

    # Classify concepts for sequencing.
    mastered_keys = {
        key for key, state in concept_levels.items() if state == "mastered"
    }
    failed_keys = {key for key, state in concept_levels.items() if state == "failed"}
    weak_keys = set(weaknesses)

    ordered = _topological_order(concepts, prereq_map)

    steps: list[PathStepPayload] = []
    order_index = 0

    # 1. Prerequisite remediation first (revise steps), in dependency order.
    for concept in ordered:
        if concept.key in mastered_keys:
            continue
        if concept.key in missing_prereqs or any(
            p.key in failed_keys or p.key not in mastered_keys
            for p in prereq_map.get(concept.id, [])
        ):
            if concept.key in failed_keys or concept.key in missing_prereqs:
                rationale = (
                    f"Build the foundation for {concept.label} before advancing: "
                    f"the diagnostic identified this as a prerequisite gap."
                )
                steps.append(_make_step_payload(
                    db, user.id, None, concept, LearningPathStepType.REVISE,
                    order_index, rationale,
                ))
                order_index += 1

    # 2. Learn steps for concepts at/above the starting level not yet mastered.
    level_rank = diagnostic_service.DIFFICULTY_ORDER.index(starting_level) if starting_level in diagnostic_service.DIFFICULTY_ORDER else 0
    for concept in ordered:
        if concept.key in mastered_keys:
            continue
        if concept.key in {s.concept_key for s in steps if s.concept_key}:
            continue
        rank = diagnostic_service.DIFFICULTY_ORDER.index(concept.difficulty_level) if concept.difficulty_level in diagnostic_service.DIFFICULTY_ORDER else 0
        if rank < level_rank:
            continue  # handled by remediation or below starting level
        rationale = (
            f"Learn {concept.label} at the {concept.difficulty_level} level."
            + (f" It builds on {', '.join(p.label for p in prereq_map.get(concept.id, []))}" if prereq_map.get(concept.id) else "")
        )
        step_type = LearningPathStepType.PRACTICE if concept.key in weak_keys else LearningPathStepType.LEARN
        steps.append(_make_step_payload(
            db, user.id, None, concept, step_type, order_index, rationale,
        ))
        order_index += 1

    # 3. Assessment checkpoint at the end.
    steps.append(_make_step_payload(
        db, user.id, None, None, LearningPathStepType.ASSESS, order_index,
        "Assess checkpoint: confirm mastery of the recommended concepts.",
    ))

    path = LearningPath(
        user_id=user.id,
        domain_id=domain.id,
        diagnostic_result_id=result.id,
        starting_level=starting_level,
        status=LearningPathStatus.ACTIVE,
        title=f"{domain.label} — personalized learning path",
        description=(
            f"Starting level: {starting_level}. "
            f"Prerequisite gaps: {', '.join(missing_prereqs) if missing_prereqs else 'none'}."
        ),
        path_data={
            "diagnostic_result_id": result.id,
            "missing_prerequisites": missing_prereqs,
            "strengths": strengths,
            "weaknesses": weaknesses,
        },
    )
    db.add(path)
    db.flush()

    # Persist steps.
    step_models: list[LearningPathStep] = []
    for i, payload in enumerate(steps):
        step = LearningPathStep(
            path_id=path.id,
            concept_id=payload.concept_key and None,
            subject_id=None,
            objective_id=None,
            lesson_id=None,
            step_type=payload.step_type,
            order_index=i,
            rationale=payload.rationale,
            mastery_required=MASTERY_THRESHOLD,
            status="pending",
            mastery_threshold=payload.mastery_threshold,
        )
        # Resolve concept id from key.
        if payload.concept_key:
            step.concept_id = concept_by_id and next(
                (cid for cid, c in concept_by_id.items() if c.key == payload.concept_key),
                None,
            )
        db.add(step)
        step_models.append(step)
    db.flush()

    db.commit()
    db.refresh(path)

    return _path_payload(db, path)


def _make_step_payload(
    db: Session,
    user_id: int,
    path_id: Optional[int],
    concept: Optional[Concept],
    step_type: str,
    order_index: int,
    rationale: str,
) -> PathStepPayload:
    concept_key = concept.key if concept else None
    concept_label = concept.label if concept else None
    subject_label = None
    if concept is not None:
        from app.models.adaptive_learning import Subject

        subject = db.query(Subject).filter(Subject.id == concept.subject_id).first()
        subject_label = subject.label if subject else None
    return PathStepPayload(
        step_id=0,
        concept_key=concept_key,
        concept_label=concept_label,
        subject_label=subject_label,
        step_type=step_type,
        order_index=order_index,
        rationale=rationale,
        mastery_threshold=MASTERY_THRESHOLD,
        status="pending",
    )


def _path_payload(db: Session, path: LearningPath) -> LearningPathPayload:
    domain = db.query(AcademicDomain).filter(AcademicDomain.id == path.domain_id).first()
    steps = []
    for step in path.steps:
        concept = step.concept
        subject_label = None
        concept_key = concept.key if concept else None
        concept_label = concept.label if concept else None
        if concept is not None:
            from app.models.adaptive_learning import Subject

            subject = db.query(Subject).filter(Subject.id == concept.subject_id).first()
            subject_label = subject.label if subject else None
        steps.append(
            PathStepPayload(
                step_id=step.id,
                concept_key=concept_key,
                concept_label=concept_label,
                subject_label=subject_label,
                step_type=step.step_type,
                order_index=step.order_index,
                rationale=step.rationale,
                mastery_threshold=step.mastery_threshold,
                status=step.status,
            )
        )
    result = (
        db.query(DiagnosticResult).filter(DiagnosticResult.id == path.diagnostic_result_id).first()
    )
    missing = result.missing_prerequisites if result else []
    return LearningPathPayload(
        path_id=path.id,
        domain_key=domain.key if domain else "",
        domain_label=domain.label if domain else "",
        starting_level=path.starting_level,
        status=path.status,
        title=path.title,
        description=path.description,
        steps=steps,
        prerequisite_gaps=list(missing or []),
        mastery_requirement=MASTERY_THRESHOLD,
    )


def get_learning_path(db: Session, path_id: int, user) -> Optional[LearningPathPayload]:
    path = (
        db.query(LearningPath).filter(LearningPath.id == path_id, LearningPath.user_id == user.id).first()
    )
    if path is None:
        return None
    return _path_payload(db, path)


def get_next_step(
    db: Session, path_id: int, user
) -> Optional[PathStepPayload]:
    path = (
        db.query(LearningPath).filter(LearningPath.id == path_id, LearningPath.user_id == user.id).first()
    )
    if path is None:
        return None
    step = (
        db.query(LearningPathStep)
        .filter(LearningPathStep.path_id == path_id, LearningPathStep.status == "pending")
        .order_by(LearningPathStep.order_index.asc())
        .first()
    )
    if step is None:
        return None
    concept = step.concept
    subject_label = None
    concept_key = concept.key if concept else None
    concept_label = concept.label if concept else None
    if concept is not None:
        from app.models.adaptive_learning import Subject
        subject = db.query(Subject).filter(Subject.id == concept.subject_id).first()
        subject_label = subject.label if subject else None
    return PathStepPayload(
        step_id=step.id,
        concept_key=concept_key,
        concept_label=concept_label,
        subject_label=subject_label,
        step_type=step.step_type,
        order_index=step.order_index,
        rationale=step.rationale,
        mastery_threshold=step.mastery_threshold,
        status=step.status,
    )


def record_step_outcome(
    db: Session,
    path_id: int,
    user,
    step_id: int,
    *,
    mastered: bool,
    score: Optional[float] = None,
) -> dict:
    """Record the outcome of a learning-path step and revise the path if needed."""
    path = (
        db.query(LearningPath).filter(LearningPath.id == path_id, LearningPath.user_id == user.id).first()
    )
    if path is None:
        raise ValueError("Learning path not found")
    step = (
        db.query(LearningPathStep)
        .filter(LearningPathStep.id == step_id, LearningPathStep.path_id == path_id).first()
    )
    if step is None:
        raise ValueError("Path step not found")

    step.status = "completed" if mastered else "in_progress"
    step.completed_at = datetime.now(timezone.utc) if mastered else None
    db.add(step)

    revision_reason = None
    revision_trigger = None
    if mastered:
        if step.concept_id is not None:
            mastery = (
                db.query(StudentConceptMastery)
                .filter(
                    StudentConceptMastery.user_id == user.id,
                    StudentConceptMastery.concept_id == step.concept_id,
                )
                .first()
            )
            if mastery is None:
                mastery = StudentConceptMastery(
                    user_id=user.id,
                    concept_id=step.concept_id,
                    estimated_mastery=0.0,
                    confidence=0.0,
                    evidence_count=0,
                    mastery_state="not_started",
                )
                db.add(mastery)
                db.flush()
            signal = score if score is not None else 1.0
            mastery.estimated_mastery = max(
                0.0, min(1.0, mastery.estimated_mastery + 0.3 * (signal - mastery.estimated_mastery))
            )
            mastery.evidence_count += 1
            if mastery.estimated_mastery >= MASTERY_THRESHOLD:
                mastery.mastery_state = "mastered"
            mastery.last_interaction_at = datetime.now(timezone.utc)
            db.add(mastery)
            revision_reason = f"Mastered {step.concept.label if step.concept else step.step_type}; advancing along the path."
        revision_trigger = "mastery_achieved"
    else:
        revision_reason = (
            f"Did not demonstrate mastery of {step.concept.label if step.concept else step.step_type}; "
            "recommending prerequisite revision."
        )
        revision_trigger = "poor_performance"
        # Insert a prerequisite revision step right after this one if the concept has prerequisites.
        if step.concept_id is not None:
            concept = db.query(Concept).filter(Concept.id == step.concept_id).first()
            if concept is not None:
                prereqs = (
                    db.query(ConceptPrerequisite)
                    .filter(ConceptPrerequisite.concept_id == concept.id, ConceptPrerequisite.requirement_type == "required")
                    .all()
                )
                insert_at = step.order_index + 1
                for prereq in prereqs:
                    prereq_concept = db.query(Concept).filter(Concept.id == prereq.prerequisite_concept_id).first()
                    if prereq_concept is None:
                        continue
                    rev_step = LearningPathStep(
                        path_id=path.id,
                        concept_id=prereq_concept.id,
                        subject_id=None,
                        objective_id=None,
                        lesson_id=None,
                        step_type=LearningPathStepType.REVISE,
                        order_index=insert_at,
                        rationale=(
                            f"Revision: review {prereq_concept.label} — a prerequisite for {concept.label}."
                        ),
                        mastery_required=MASTERY_THRESHOLD,
                        status="pending",
                        mastery_threshold=MASTERY_THRESHOLD,
                    )
                    db.add(rev_step)
                    insert_at += 1
                # Shift subsequent step order indices.
                later = (
                    db.query(LearningPathStep)
                    .filter(LearningPathStep.path_id == path.id, LearningPathStep.order_index >= insert_at)
                    .all()
                )
                for later_step in later:
                    later_step.order_index += len(prereqs)
                    db.add(later_step)

    if revision_reason:
        db.add(
            PathRevision(
                path_id=path.id,
                revised_from_step_id=step.id,
                reason=revision_reason,
                trigger=revision_trigger,
            )
        )

    db.commit()
    return {
        "path_id": path.id,
        "step_id": step.id,
        "step_status": step.status,
        "mastered": mastered,
        "revision": {
            "reason": revision_reason,
            "trigger": revision_trigger,
        } if revision_reason else None,
    }
