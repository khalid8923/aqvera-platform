"""Content Studio service layer: versioned lessons, learning objectives,
prerequisites, AI generation drafts, QA validation, visual content, and
review/approval workflow.

All functions are additive to the existing course/study/academic architecture.
No existing table is modified; student attempts, progress, and assessment
results are preserved through explicit versioning relationships.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, func

from app.models.course import User, Course, Lesson
from app.models.study import Topic
from app.models.content import (
    LessonVersion,
    LearningObjective,
    LessonPrerequisite,
    ContentGenerationDraft,
    ContentValidationRecord,
    VisualContent,
    ContentReview,
)
from app.schemas import content as content_schemas


# ---------------------------------------------------------------------------
# Lesson versions
# ---------------------------------------------------------------------------

def list_lesson_versions(db: Session, lesson_id: int) -> List[LessonVersion]:
    return (
        db.query(LessonVersion)
        .filter(LessonVersion.lesson_id == lesson_id)
        .order_by(LessonVersion.id.desc())
        .all()
    )


def get_lesson_version(db: Session, version_id: int) -> Optional[LessonVersion]:
    return db.query(LessonVersion).filter(LessonVersion.id == version_id).first()


def create_lesson_version(
    db: Session,
    lesson_id: int,
    version_in: content_schemas.LessonVersionCreate,
    created_by: Optional[int],
) -> Optional[LessonVersion]:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        return None
    version = LessonVersion(
        lesson_id=lesson_id,
        version_label=version_in.version_label,
        title=version_in.title,
        content=version_in.content,
        content_type=version_in.content_type or "text",
        order_index=version_in.order_index if version_in.order_index is not None else 0,
        estimated_minutes=version_in.estimated_minutes,
        state=version_in.state or "draft",
        change_summary=version_in.change_summary,
        created_by=created_by,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


def update_lesson_version(
    db: Session,
    version_id: int,
    version_in: content_schemas.LessonVersionUpdate,
) -> Optional[LessonVersion]:
    version = get_lesson_version(db, version_id)
    if not version:
        return None
    data = version_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(version, field, value)
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


def publish_lesson_version(
    db: Session,
    lesson_id: int,
    publish_in: content_schemas.LessonVersionPublish,
    owner_id: int,
) -> Optional[LessonVersion]:
    """Publish a specific lesson version.

    Ensures only one version per lesson is ``published`` at a time by
    archiving any previously published version. The underlying Lesson row
    is updated to mirror the published version so the student-facing lesson
    endpoint continues to work unchanged.
    """
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        return None
    # Verify ownership via topic -> course.
    topic = db.query(Topic).filter(Topic.id == lesson.topic_id).first()
    if not topic:
        return None
    course = db.query(Course).filter(Course.id == topic.course_id, Course.owner_id == owner_id).first()
    if not course:
        return None

    version = (
        db.query(LessonVersion)
        .filter(LessonVersion.lesson_id == lesson_id, LessonVersion.version_label == publish_in.version_label)
        .first()
    )
    if not version:
        return None

    # Archive any previously published version of this lesson.
    db.query(LessonVersion).filter(
        LessonVersion.lesson_id == lesson_id, LessonVersion.state == "published"
    ).update({LessonVersion.state: "archived"}, synchronize_session=False)

    version.state = "published"
    version.published_at = func.now()
    if publish_in.change_summary is not None:
        version.change_summary = publish_in.change_summary

    # Mirror published content onto the Lesson row for student-facing reads.
    lesson.title = version.title
    lesson.content = version.content
    lesson.content_type = version.content_type
    lesson.order_index = version.order_index
    lesson.estimated_minutes = version.estimated_minutes
    lesson.is_published = True

    db.add(version)
    db.add(lesson)
    db.commit()
    db.refresh(version)
    return version


def archive_lesson_version(
    db: Session, version_id: int, owner_id: int
) -> Optional[LessonVersion]:
    version = get_lesson_version(db, version_id)
    if not version:
        return None
    lesson = db.query(Lesson).filter(Lesson.id == version.lesson_id).first()
    topic = db.query(Topic).filter(Topic.id == lesson.topic_id).first()
    course = (
        db.query(Course)
        .filter(Course.id == topic.course_id, Course.owner_id == owner_id)
        .first()
    )
    if not course:
        return None
    version.state = "archived"
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


# ---------------------------------------------------------------------------
# Learning objectives
# ---------------------------------------------------------------------------

def list_learning_objectives(
    db: Session, course_id: int, lesson_id: Optional[int] = None
) -> List[LearningObjective]:
    query = db.query(LearningObjective).filter(LearningObjective.course_id == course_id)
    if lesson_id is not None:
        query = query.filter(LearningObjective.lesson_id == lesson_id)
    return query.order_by(LearningObjective.order_index, LearningObjective.id).all()


def get_learning_objective(db: Session, objective_id: int) -> Optional[LearningObjective]:
    return db.query(LearningObjective).filter(LearningObjective.id == objective_id).first()


def create_learning_objective(
    db: Session,
    course_id: int,
    objective_in: content_schemas.LearningObjectiveCreate,
) -> Optional[LearningObjective]:
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return None
    objective = LearningObjective(
        course_id=course_id,
        lesson_id=objective_in.lesson_id,
        code=objective_in.code,
        statement=objective_in.statement,
        bloom_level=objective_in.bloom_level,
        difficulty=objective_in.difficulty,
        order_index=objective_in.order_index if objective_in.order_index is not None else 0,
        is_core=objective_in.is_core if objective_in.is_core is not None else True,
    )
    db.add(objective)
    db.commit()
    db.refresh(objective)
    return objective


def update_learning_objective(
    db: Session,
    objective_id: int,
    objective_in: content_schemas.LearningObjectiveUpdate,
) -> Optional[LearningObjective]:
    objective = get_learning_objective(db, objective_id)
    if not objective:
        return None
    data = objective_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(objective, field, value)
    db.add(objective)
    db.commit()
    db.refresh(objective)
    return objective


def delete_learning_objective(db: Session, objective_id: int) -> bool:
    objective = get_learning_objective(db, objective_id)
    if not objective:
        return False
    db.delete(objective)
    db.commit()
    return True


# ---------------------------------------------------------------------------
# Lesson prerequisites
# ---------------------------------------------------------------------------

def list_lesson_prerequisites(db: Session, course_id: int) -> List[LessonPrerequisite]:
    return (
        db.query(LessonPrerequisite)
        .filter(LessonPrerequisite.course_id == course_id)
        .order_by(LessonPrerequisite.lesson_id, LessonPrerequisite.id)
        .all()
    )


def create_lesson_prerequisite(
    db: Session,
    course_id: int,
    prereq_in: content_schemas.LessonPrerequisiteCreate,
) -> Optional[LessonPrerequisite]:
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return None
    # Both lessons must belong to the course.
    lesson = (
        db.query(Lesson)
        .join(Topic, Lesson.topic_id == Topic.id)
        .filter(Lesson.id == prereq_in.lesson_id, Topic.course_id == course_id)
        .first()
    )
    prereq = (
        db.query(Lesson)
        .join(Topic, Lesson.topic_id == Topic.id)
        .filter(Lesson.id == prereq_in.prerequisite_lesson_id, Topic.course_id == course_id)
        .first()
    )
    if not lesson or not prereq:
        return None
    existing = (
        db.query(LessonPrerequisite)
        .filter(
            LessonPrerequisite.lesson_id == prereq_in.lesson_id,
            LessonPrerequisite.prerequisite_lesson_id == prereq_in.prerequisite_lesson_id,
        )
        .first()
    )
    if existing:
        return existing
    prereq_record = LessonPrerequisite(
        course_id=course_id,
        lesson_id=prereq_in.lesson_id,
        prerequisite_lesson_id=prereq_in.prerequisite_lesson_id,
        requirement_type=prereq_in.requirement_type or "required",
    )
    db.add(prereq_record)
    db.commit()
    db.refresh(prereq_record)
    return prereq_record


def delete_lesson_prerequisite(db: Session, prereq_id: int) -> bool:
    row = (
        db.query(LessonPrerequisite)
        .filter(LessonPrerequisite.id == prereq_id)
        .first()
    )
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


# ---------------------------------------------------------------------------
# Content generation drafts (AI-assisted, draft-first, no auto-publish)
# ---------------------------------------------------------------------------

def list_generation_drafts(
    db: Session, course_id: int, status: Optional[str] = None
) -> List[ContentGenerationDraft]:
    query = db.query(ContentGenerationDraft).filter(
        ContentGenerationDraft.course_id == course_id
    )
    if status:
        query = query.filter(ContentGenerationDraft.status == status)
    return query.order_by(ContentGenerationDraft.created_at.desc()).all()


def get_generation_draft(db: Session, draft_id: int) -> Optional[ContentGenerationDraft]:
    return db.query(ContentGenerationDraft).filter(ContentGenerationDraft.id == draft_id).first()


def create_generation_draft(
    db: Session,
    course_id: int,
    draft_in: content_schemas.ContentGenerationDraftCreate,
    generated_by_user_id: int,
    provider: str = "mock",
    model: Optional[str] = None,
    estimated_cost_usd: float = 0.0,
) -> Optional[ContentGenerationDraft]:
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return None
    draft = ContentGenerationDraft(
        course_id=course_id,
        lesson_id=draft_in.lesson_id,
        generated_by_user_id=generated_by_user_id,
        provider=provider,
        model=model,
        content_type=draft_in.content_type,
        title=draft_in.title,
        content=draft_in.content,
        rationale=draft_in.rationale,
        source_refs=draft_in.source_refs,
        status="pending_review",
        estimated_cost_usd=estimated_cost_usd,
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


def review_generation_draft(
    db: Session,
    draft_id: int,
    review_in: content_schemas.ContentGenerationDraftReview,
    reviewed_by: int,
) -> Optional[ContentGenerationDraft]:
    draft = get_generation_draft(db, draft_id)
    if not draft:
        return None
    if draft.status != "pending_review":
        return draft  # already decided; idempotent no-op
    draft.status = review_in.status
    draft.reviewed_by = reviewed_by
    from datetime import datetime, timezone
    draft.reviewed_at = datetime.now(timezone.utc)
    draft.review_note = review_in.review_note
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


def promote_draft_to_version(
    db: Session,
    draft_id: int,
    version_label: str,
    owner_id: int,
) -> Optional[LessonVersion]:
    """Promote an approved generation draft into a published LessonVersion.

    The draft must be approved. Creates a new lesson version in ``published``
    state and marks the draft as ``superseded``.
    """
    draft = get_generation_draft(db, draft_id)
    if not draft or draft.status != "approved":
        return None
    lesson = None
    if draft.lesson_id:
        lesson = db.query(Lesson).filter(Lesson.id == draft.lesson_id).first()
    if not lesson:
        return None
    topic = db.query(Topic).filter(Topic.id == lesson.topic_id).first()
    course = (
        db.query(Course)
        .filter(Course.id == topic.course_id, Course.owner_id == owner_id)
        .first()
    )
    if not course:
        return None

    # Archive any previously published version of this lesson.
    db.query(LessonVersion).filter(
        LessonVersion.lesson_id == lesson.id, LessonVersion.state == "published"
    ).update({LessonVersion.state: "archived"}, synchronize_session=False)

    version = LessonVersion(
        lesson_id=lesson.id,
        version_label=version_label,
        title=draft.title,
        content=draft.content,
        content_type=draft.content_type,
        state="published",
        is_ai_generated=True,
        ai_provider=draft.provider,
        ai_model=draft.model,
        generated_draft_id=draft.id,
        change_summary="Promoted from approved AI generation draft",
        created_by=owner_id,
        published_at=func.now(),
    )
    db.add(version)
    db.commit()
    db.refresh(version)

    # Mirror onto Lesson row for student-facing reads.
    lesson.title = version.title
    lesson.content = version.content
    lesson.content_type = version.content_type
    lesson.is_published = True

    # Mark draft superseded and link.
    draft.status = "superseded"
    draft.promoted_version_id = version.id
    db.add(lesson)
    db.add(draft)
    db.commit()
    db.refresh(version)
    return version


# ---------------------------------------------------------------------------
# Content validation records (QA)
# ---------------------------------------------------------------------------

def list_validation_records(
    db: Session, course_id: int, lesson_id: Optional[int] = None
) -> List[ContentValidationRecord]:
    query = db.query(ContentValidationRecord).filter(
        ContentValidationRecord.course_id == course_id
    )
    if lesson_id is not None:
        query = query.filter(ContentValidationRecord.lesson_id == lesson_id)
    return query.order_by(ContentValidationRecord.created_at.desc()).all()


def create_validation_record(
    db: Session,
    course_id: int,
    record_in: content_schemas.ContentValidationRecordCreate,
    validated_by_user_id: Optional[int] = None,
) -> Optional[ContentValidationRecord]:
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return None
    record = ContentValidationRecord(
        course_id=course_id,
        lesson_id=record_in.lesson_id,
        lesson_version_id=record_in.lesson_version_id,
        validated_by_user_id=validated_by_user_id,
        validation_type=record_in.validation_type,
        passed=record_in.passed if record_in.passed is not None else False,
        score=record_in.score,
        checks=record_in.checks,
        findings=record_in.findings,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


# ---------------------------------------------------------------------------
# Visual content
# ---------------------------------------------------------------------------

def list_visual_content(
    db: Session, course_id: int, lesson_id: Optional[int] = None, kind: Optional[str] = None
) -> List[VisualContent]:
    query = db.query(VisualContent).filter(VisualContent.course_id == course_id)
    if lesson_id is not None:
        query = query.filter(VisualContent.lesson_id == lesson_id)
    if kind:
        query = query.filter(VisualContent.kind == kind)
    return query.order_by(VisualContent.created_at.desc()).all()


def get_visual_content(db: Session, visual_id: int) -> Optional[VisualContent]:
    return db.query(VisualContent).filter(VisualContent.id == visual_id).first()


def create_visual_content(
    db: Session,
    course_id: int,
    visual_in: content_schemas.VisualContentCreate,
    created_by: Optional[int],
) -> Optional[VisualContent]:
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return None
    lesson = db.query(Lesson).filter(Lesson.id == visual_in.lesson_id).first()
    if not lesson:
        return None
    visual = VisualContent(
        course_id=course_id,
        lesson_id=visual_in.lesson_id,
        objective_id=visual_in.objective_id,
        kind=visual_in.kind,
        title=visual_in.title,
        spec=visual_in.spec,
        alt_text=visual_in.alt_text,
        render_hints=visual_in.render_hints,
        created_by=created_by,
    )
    db.add(visual)
    db.commit()
    db.refresh(visual)
    return visual


def update_visual_content(
    db: Session,
    visual_id: int,
    visual_in: content_schemas.VisualContentUpdate,
) -> Optional[VisualContent]:
    visual = get_visual_content(db, visual_id)
    if not visual:
        return None
    data = visual_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(visual, field, value)
    db.add(visual)
    db.commit()
    db.refresh(visual)
    return visual


def delete_visual_content(db: Session, visual_id: int) -> bool:
    visual = get_visual_content(db, visual_id)
    if not visual:
        return False
    db.delete(visual)
    db.commit()
    return True


# ---------------------------------------------------------------------------
# Content reviews
# ---------------------------------------------------------------------------

def list_content_reviews(
    db: Session, course_id: int, lesson_id: Optional[int] = None
) -> List[ContentReview]:
    query = db.query(ContentReview).filter(ContentReview.course_id == course_id)
    if lesson_id is not None:
        query = query.filter(ContentReview.lesson_id == lesson_id)
    return query.order_by(ContentReview.reviewed_at.desc()).all()


def create_content_review(
    db: Session,
    course_id: int,
    review_in: content_schemas.ContentReviewCreate,
    reviewed_by: int,
) -> Optional[ContentReview]:
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return None
    review = ContentReview(
        course_id=course_id,
        lesson_id=review_in.lesson_id,
        lesson_version_id=review_in.lesson_version_id,
        generation_draft_id=review_in.generation_draft_id,
        reviewed_by=reviewed_by,
        decision=review_in.decision,
        note=review_in.note,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


# ---------------------------------------------------------------------------
# Deterministic QA validation helpers
# ---------------------------------------------------------------------------

def validate_lesson_content_deterministic(
    db: Session,
    course_id: int,
    lesson_id: Optional[int] = None,
    lesson_version_id: Optional[int] = None,
    validated_by_user_id: Optional[int] = None,
) -> ContentValidationRecord:
    """Run deterministic QA checks on a lesson / lesson version.

    Checks (deterministic, no AI):
    - objective coverage: lesson has at least one linked learning objective
    - content present: non-empty content
    - citations: any referenced source keys resolve to known academic sources
    Returns a ContentValidationRecord (also persisted).
    """
    from app.models.academic import AcademicSource

    lesson = None
    if lesson_id:
        lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    content = lesson.content if lesson else ""
    title = lesson.title if lesson else ""

    checks: List[Dict[str, Any]] = []
    passed = True
    findings_parts: List[str] = []

    # 1. Objective coverage
    objectives = db.query(LearningObjective).filter(
        LearningObjective.course_id == course_id,
        or_(LearningObjective.lesson_id == lesson_id, lesson_id is None),
    ).all()
    has_objectives = len(objectives) > 0
    checks.append({
        "check": "objective_coverage",
        "passed": has_objectives,
        "detail": f"{len(objectives)} objective(s) linked to this lesson.",
    })
    if not has_objectives:
        passed = False
        findings_parts.append("No learning objectives linked to this lesson.")

    # 2. Content present
    has_content = bool(content and content.strip())
    checks.append({
        "check": "content_present",
        "passed": has_content,
        "detail": "Lesson content is non-empty." if has_content else "Lesson content is empty.",
    })
    if not has_content:
        passed = False
        findings_parts.append("Lesson content is empty.")

    # 3. Citations resolve (look for [source_key] style references)
    import re
    source_keys = set(re.findall(r"\[([A-Za-z0-9_-]{3,64})\]", content))
    unresolved: List[str] = []
    if source_keys:
        known = {
            s.source_key
            for s in db.query(AcademicSource).filter(
                AcademicSource.source_key.in_(list(source_keys))
            ).all()
        }
        unresolved = sorted(source_keys - known)
    citations_ok = len(unresolved) == 0
    checks.append({
        "check": "citation_integrity",
        "passed": citations_ok,
        "detail": f"{len(source_keys)} citation(s); {len(unresolved)} unresolved."
        if source_keys
        else "No citations found.",
    })
    if not citations_ok:
        passed = False
        findings_parts.append(f"Unresolved citations: {', '.join(unresolved)}.")

    score = (sum(1 for c in checks if c["passed"]) / len(checks) * 100.0) if checks else 100.0
    findings = "; ".join(findings_parts) if findings_parts else "All deterministic checks passed."

    record = ContentValidationRecord(
        course_id=course_id,
        lesson_id=lesson_id,
        lesson_version_id=lesson_version_id,
        validated_by_user_id=validated_by_user_id,
        validation_type="deterministic",
        passed=passed,
        score=round(score, 2),
        checks=checks,
        findings=findings,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
