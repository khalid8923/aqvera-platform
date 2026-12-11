"""Content Studio API routes: versioned lessons, learning objectives,
prerequisites, AI generation drafts, QA validation, visual content, and
review/approval workflow.

All routes require authentication and enforce course ownership (RBAC) in the
backend. Hiding buttons in the frontend is not authorization.
"""

from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db_session, get_current_user
from app.models.course import User, Course, Lesson
from app.models.study import Topic
from app.models.content import (
    LessonVersion,
    LearningObjective,
    LessonPrerequisite,
    ContentGenerationDraft,
    VisualContent,
)
from app.schemas import content as content_schemas
from app.services import content as content_service

router = APIRouter(prefix="/content", tags=["content"])


def _require_course_owner(db: Session, course_id: int, user_id: int) -> Course:
    course = db.query(Course).filter(Course.id == course_id, Course.owner_id == user_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


def _lesson_in_course(db: Session, lesson_id: int, course_id: int) -> Optional[Lesson]:
    return (
        db.query(Lesson)
        .join(Topic, Lesson.topic_id == Topic.id)
        .filter(Lesson.id == lesson_id, Topic.course_id == course_id)
        .first()
    )


# ---------------------------------------------------------------------------
# Lesson versions
# ---------------------------------------------------------------------------

@router.get(
    "/courses/{course_id}/lessons/{lesson_id}/versions",
    response_model=List[content_schemas.LessonVersionRead],
)
def list_lesson_versions(
    course_id: int,
    lesson_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    if not _lesson_in_course(db, lesson_id, course_id):
        raise HTTPException(status_code=404, detail="Lesson not found")
    return content_service.list_lesson_versions(db, lesson_id)


@router.post(
    "/courses/{course_id}/lessons/{lesson_id}/versions",
    response_model=content_schemas.LessonVersionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_lesson_version_route(
    course_id: int,
    lesson_id: int,
    version_in: content_schemas.LessonVersionCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    if not _lesson_in_course(db, lesson_id, course_id):
        raise HTTPException(status_code=404, detail="Lesson not found")
    version = content_service.create_lesson_version(
        db, lesson_id, version_in, created_by=current_user.id
    )
    if not version:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return version


@router.patch(
    "/versions/{version_id}",
    response_model=content_schemas.LessonVersionRead,
)
def update_lesson_version_route(
    version_id: int,
    version_in: content_schemas.LessonVersionUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    version = db.query(LessonVersion).filter(LessonVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    lesson = db.query(Lesson).filter(Lesson.id == version.lesson_id).first()
    topic = db.query(Topic).filter(Topic.id == lesson.topic_id).first()
    course = (
        db.query(Course)
        .filter(Course.id == topic.course_id, Course.owner_id == current_user.id)
        .first()
    )
    if not course:
        raise HTTPException(status_code=403, detail="Not the course owner")
    updated = content_service.update_lesson_version(db, version_id, version_in)
    if not updated:
        raise HTTPException(status_code=404, detail="Version not found")
    return updated


@router.post(
    "/courses/{course_id}/lessons/{lesson_id}/publish",
    response_model=content_schemas.LessonVersionRead,
)
def publish_lesson_version_route(
    course_id: int,
    lesson_id: int,
    publish_in: content_schemas.LessonVersionPublish,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    version = content_service.publish_lesson_version(
        db, lesson_id, publish_in, owner_id=current_user.id
    )
    if not version:
        raise HTTPException(status_code=404, detail="Lesson or version not found")
    return version


@router.patch(
    "/versions/{version_id}/archive",
    response_model=content_schemas.LessonVersionRead,
)
def archive_lesson_version_route(
    version_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    version = db.query(LessonVersion).filter(LessonVersion.id == version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    lesson = db.query(Lesson).filter(Lesson.id == version.lesson_id).first()
    topic = db.query(Topic).filter(Topic.id == lesson.topic_id).first()
    course = (
        db.query(Course)
        .filter(Course.id == topic.course_id, Course.owner_id == current_user.id)
        .first()
    )
    if not course:
        raise HTTPException(status_code=403, detail="Not the course owner")
    archived = content_service.archive_lesson_version(db, version_id, owner_id=current_user.id)
    if not archived:
        raise HTTPException(status_code=404, detail="Version not found")
    return archived


# ---------------------------------------------------------------------------
# Learning objectives
# ---------------------------------------------------------------------------

@router.get(
    "/courses/{course_id}/objectives",
    response_model=List[content_schemas.LearningObjectiveRead],
)
def list_objectives(
    course_id: int,
    lesson_id: Optional[int] = Query(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    return content_service.list_learning_objectives(db, course_id, lesson_id=lesson_id)


@router.post(
    "/courses/{course_id}/objectives",
    response_model=content_schemas.LearningObjectiveRead,
    status_code=status.HTTP_201_CREATED,
)
def create_objective(
    course_id: int,
    objective_in: content_schemas.LearningObjectiveCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    objective = content_service.create_learning_objective(db, course_id, objective_in)
    if not objective:
        raise HTTPException(status_code=404, detail="Course not found")
    return objective


@router.patch(
    "/objectives/{objective_id}",
    response_model=content_schemas.LearningObjectiveRead,
)
def update_objective(
    objective_id: int,
    objective_in: content_schemas.LearningObjectiveUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    objective = db.query(LearningObjective).filter(LearningObjective.id == objective_id).first()
    if not objective:
        raise HTTPException(status_code=404, detail="Objective not found")
    _require_course_owner(db, objective.course_id, current_user.id)
    updated = content_service.update_learning_objective(db, objective_id, objective_in)
    if not updated:
        raise HTTPException(status_code=404, detail="Objective not found")
    return updated


@router.delete("/objectives/{objective_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_objective(
    objective_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    objective = db.query(LearningObjective).filter(LearningObjective.id == objective_id).first()
    if not objective:
        raise HTTPException(status_code=404, detail="Objective not found")
    _require_course_owner(db, objective.course_id, current_user.id)
    success = content_service.delete_learning_objective(db, objective_id)
    if not success:
        raise HTTPException(status_code=404, detail="Objective not found")
    return None


# ---------------------------------------------------------------------------
# Lesson prerequisites
# ---------------------------------------------------------------------------

@router.get(
    "/courses/{course_id}/prerequisites",
    response_model=List[content_schemas.LessonPrerequisiteRead],
)
def list_prerequisites(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    return content_service.list_lesson_prerequisites(db, course_id)


@router.post(
    "/courses/{course_id}/prerequisites",
    response_model=content_schemas.LessonPrerequisiteRead,
    status_code=status.HTTP_201_CREATED,
)
def create_prerequisite(
    course_id: int,
    prereq_in: content_schemas.LessonPrerequisiteCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    prereq = content_service.create_lesson_prerequisite(db, course_id, prereq_in)
    if not prereq:
        raise HTTPException(status_code=404, detail="Course or lesson not found")
    return prereq


@router.delete("/prerequisites/{prereq_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_prerequisite(
    prereq_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    prereq = (
        db.query(LessonPrerequisite).filter(LessonPrerequisite.id == prereq_id).first()
    )
    if not prereq:
        raise HTTPException(status_code=404, detail="Prerequisite not found")
    _require_course_owner(db, prereq.course_id, current_user.id)
    success = content_service.delete_lesson_prerequisite(db, prereq_id)
    if not success:
        raise HTTPException(status_code=404, detail="Prerequisite not found")
    return None


# ---------------------------------------------------------------------------
# Content generation drafts (AI-assisted, draft-first)
# ---------------------------------------------------------------------------

@router.get(
    "/courses/{course_id}/drafts",
    response_model=List[content_schemas.ContentGenerationDraftRead],
)
def list_drafts(
    course_id: int,
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    return content_service.list_generation_drafts(db, course_id, status=status)


@router.post(
    "/courses/{course_id}/drafts",
    response_model=content_schemas.ContentGenerationDraftRead,
    status_code=status.HTTP_201_CREATED,
)
def create_draft(
    course_id: int,
    draft_in: content_schemas.ContentGenerationDraftCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    draft = content_service.create_generation_draft(
        db,
        course_id,
        draft_in,
        generated_by_user_id=current_user.id,
        provider="mock",
        estimated_cost_usd=0.0,
    )
    if not draft:
        raise HTTPException(status_code=404, detail="Course not found")
    return draft


@router.patch(
    "/drafts/{draft_id}/review",
    response_model=content_schemas.ContentGenerationDraftRead,
)
def review_draft(
    draft_id: int,
    review_in: content_schemas.ContentGenerationDraftReview,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    draft = db.query(ContentGenerationDraft).filter(ContentGenerationDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    _require_course_owner(db, draft.course_id, current_user.id)
    updated = content_service.review_generation_draft(
        db, draft_id, review_in, reviewed_by=current_user.id
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Draft not found")
    return updated


@router.post(
    "/drafts/{draft_id}/promote",
    response_model=content_schemas.LessonVersionRead,
)
def promote_draft(
    draft_id: int,
    version_label: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    draft = db.query(ContentGenerationDraft).filter(ContentGenerationDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    _require_course_owner(db, draft.course_id, current_user.id)
    version = content_service.promote_draft_to_version(
        db, draft_id, version_label, owner_id=current_user.id
    )
    if not version:
        raise HTTPException(status_code=400, detail="Draft must be approved before promotion")
    return version


# ---------------------------------------------------------------------------
# Content validation records (QA)
# ---------------------------------------------------------------------------

@router.get(
    "/courses/{course_id}/validations",
    response_model=List[content_schemas.ContentValidationRecordRead],
)
def list_validations(
    course_id: int,
    lesson_id: Optional[int] = Query(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    return content_service.list_validation_records(db, course_id, lesson_id=lesson_id)


@router.post(
    "/courses/{course_id}/validations",
    response_model=content_schemas.ContentValidationRecordRead,
    status_code=status.HTTP_201_CREATED,
)
def run_validation(
    course_id: int,
    validation_in: content_schemas.ContentValidationRecordCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    record = content_service.validate_lesson_content_deterministic(
        db,
        course_id=course_id,
        lesson_id=validation_in.lesson_id,
        lesson_version_id=validation_in.lesson_version_id,
        validated_by_user_id=current_user.id,
    )
    return record


# ---------------------------------------------------------------------------
# Visual content
# ---------------------------------------------------------------------------

@router.get(
    "/courses/{course_id}/visual",
    response_model=List[content_schemas.VisualContentRead],
)
def list_visual(
    course_id: int,
    lesson_id: Optional[int] = Query(None),
    kind: Optional[str] = Query(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    return content_service.list_visual_content(db, course_id, lesson_id=lesson_id, kind=kind)


@router.post(
    "/courses/{course_id}/visual",
    response_model=content_schemas.VisualContentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_visual(
    course_id: int,
    visual_in: content_schemas.VisualContentCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    visual = content_service.create_visual_content(
        db, course_id, visual_in, created_by=current_user.id
    )
    if not visual:
        raise HTTPException(status_code=404, detail="Course or lesson not found")
    return visual


@router.patch("/visual/{visual_id}", response_model=content_schemas.VisualContentRead)
def update_visual(
    visual_id: int,
    visual_in: content_schemas.VisualContentUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    visual = db.query(VisualContent).filter(VisualContent.id == visual_id).first()
    if not visual:
        raise HTTPException(status_code=404, detail="Visual content not found")
    _require_course_owner(db, visual.course_id, current_user.id)
    updated = content_service.update_visual_content(db, visual_id, visual_in)
    if not updated:
        raise HTTPException(status_code=404, detail="Visual content not found")
    return updated


@router.delete("/visual/{visual_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_visual(
    visual_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    visual = db.query(VisualContent).filter(VisualContent.id == visual_id).first()
    if not visual:
        raise HTTPException(status_code=404, detail="Visual content not found")
    _require_course_owner(db, visual.course_id, current_user.id)
    success = content_service.delete_visual_content(db, visual_id)
    if not success:
        raise HTTPException(status_code=404, detail="Visual content not found")
    return None


# ---------------------------------------------------------------------------
# Content reviews
# ---------------------------------------------------------------------------

@router.get(
    "/courses/{course_id}/reviews",
    response_model=List[content_schemas.ContentReviewRead],
)
def list_reviews(
    course_id: int,
    lesson_id: Optional[int] = Query(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    return content_service.list_content_reviews(db, course_id, lesson_id=lesson_id)


@router.post(
    "/courses/{course_id}/reviews",
    response_model=content_schemas.ContentReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def create_review(
    course_id: int,
    review_in: content_schemas.ContentReviewCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    _require_course_owner(db, course_id, current_user.id)
    review = content_service.create_content_review(
        db, course_id, review_in, reviewed_by=current_user.id
    )
    if not review:
        raise HTTPException(status_code=404, detail="Course not found")
    return review
