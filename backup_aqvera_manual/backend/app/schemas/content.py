"""Content Studio Pydantic schemas: versioned lessons, learning objectives,
prerequisites, AI generation drafts, QA validation records, visual content,
and review/approval workflow.

Follows the existing schema patterns (BaseModel, from_attributes Config,
Optional fields for updates).
"""

from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# ---------------------------------------------------------------------------
# Lesson versions
# ---------------------------------------------------------------------------

class LessonVersionBase(BaseModel):
    version_label: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    content: Optional[str] = None
    content_type: Optional[str] = "text"
    order_index: Optional[int] = 0
    estimated_minutes: Optional[int] = None
    state: Optional[str] = "draft"  # draft | review | approved | published | archived
    change_summary: Optional[str] = None


class LessonVersionCreate(LessonVersionBase):
    lesson_id: int


class LessonVersionUpdate(BaseModel):
    version_label: Optional[str] = Field(None, min_length=1, max_length=64)
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    content: Optional[str] = None
    content_type: Optional[str] = None
    order_index: Optional[int] = None
    estimated_minutes: Optional[int] = None
    state: Optional[str] = None
    change_summary: Optional[str] = None


class LessonVersionRead(LessonVersionBase):
    id: int
    lesson_id: int
    is_ai_generated: bool
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    generated_draft_id: Optional[int] = None
    created_by: Optional[int] = None
    created_at: datetime
    published_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class LessonVersionPublish(BaseModel):
    version_label: str = Field(min_length=1, max_length=64)
    change_summary: Optional[str] = None


# ---------------------------------------------------------------------------
# Learning objectives
# ---------------------------------------------------------------------------

class LearningObjectiveBase(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    statement: str = Field(min_length=1)
    bloom_level: Optional[str] = None  # remember | understand | apply | analyze | evaluate | create
    difficulty: Optional[str] = None  # beginner | intermediate | advanced
    order_index: Optional[int] = 0
    is_core: Optional[bool] = True


class LearningObjectiveCreate(LearningObjectiveBase):
    course_id: int
    lesson_id: Optional[int] = None


class LearningObjectiveUpdate(BaseModel):
    code: Optional[str] = Field(None, min_length=1, max_length=32)
    statement: Optional[str] = Field(None, min_length=1)
    bloom_level: Optional[str] = None
    difficulty: Optional[str] = None
    order_index: Optional[int] = None
    is_core: Optional[bool] = None
    lesson_id: Optional[int] = None


class LearningObjectiveRead(LearningObjectiveBase):
    id: int
    course_id: int
    lesson_id: Optional[int] = None

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Lesson prerequisites
# ---------------------------------------------------------------------------

class LessonPrerequisiteBase(BaseModel):
    lesson_id: int
    prerequisite_lesson_id: int
    requirement_type: Optional[str] = "required"  # required | recommended


class LessonPrerequisiteCreate(LessonPrerequisiteBase):
    course_id: int


class LessonPrerequisiteRead(LessonPrerequisiteBase):
    id: int
    course_id: int

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Content generation drafts (AI-assisted, draft-first, no auto-publish)
# ---------------------------------------------------------------------------

class ContentGenerationDraftBase(BaseModel):
    lesson_id: Optional[int] = None
    content_type: str = Field(min_length=1, max_length=32)  # lesson | example | quiz | summary | flashcard | visual_spec
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    rationale: Optional[str] = None
    source_refs: Optional[List[Dict[str, Any]]] = None


class ContentGenerationDraftCreate(ContentGenerationDraftBase):
    course_id: int


class ContentGenerationDraftUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    content: Optional[str] = None
    rationale: Optional[str] = None
    source_refs: Optional[List[Dict[str, Any]]] = None


class ContentGenerationDraftRead(ContentGenerationDraftBase):
    id: int
    course_id: int
    generated_by_user_id: int
    provider: str
    model: Optional[str] = None
    status: str  # pending_review | approved | rejected | superseded
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    review_note: Optional[str] = None
    promoted_version_id: Optional[int] = None
    estimated_cost_usd: float
    created_at: datetime

    class Config:
        from_attributes = True


class ContentGenerationDraftReview(BaseModel):
    status: str = Field(..., description="approved | rejected | superseded")
    review_note: Optional[str] = None


# ---------------------------------------------------------------------------
# Content validation records (QA)
# ---------------------------------------------------------------------------

class ContentValidationRecordBase(BaseModel):
    lesson_id: Optional[int] = None
    lesson_version_id: Optional[int] = None
    validation_type: str = Field(..., description="deterministic | ai_assisted | hybrid")
    passed: Optional[bool] = False
    score: Optional[float] = Field(None, ge=0, le=100)
    checks: Optional[List[Dict[str, Any]]] = None
    findings: Optional[str] = None


class ContentValidationRecordCreate(ContentValidationRecordBase):
    course_id: int


class ContentValidationRecordRead(ContentValidationRecordBase):
    id: int
    course_id: int
    validated_by_user_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Visual content
# ---------------------------------------------------------------------------

class VisualContentBase(BaseModel):
    lesson_id: int
    objective_id: Optional[int] = None
    kind: str = Field(min_length=1, max_length=32)  # diagram | chart | concept_map | process | code_example | interactive_spec
    title: str = Field(min_length=1, max_length=255)
    spec: Dict[str, Any] = Field(..., description="structured editable visual spec")
    alt_text: Optional[str] = None
    render_hints: Optional[Dict[str, Any]] = None


class VisualContentCreate(VisualContentBase):
    course_id: int


class VisualContentUpdate(BaseModel):
    objective_id: Optional[int] = None
    kind: Optional[str] = Field(None, min_length=1, max_length=32)
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    spec: Optional[Dict[str, Any]] = None
    alt_text: Optional[str] = None
    render_hints: Optional[Dict[str, Any]] = None


class VisualContentRead(VisualContentBase):
    id: int
    course_id: int
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Content reviews
# ---------------------------------------------------------------------------

class ContentReviewBase(BaseModel):
    lesson_id: Optional[int] = None
    lesson_version_id: Optional[int] = None
    generation_draft_id: Optional[int] = None
    decision: str = Field(..., description="approved | rejected | changes_requested")
    note: Optional[str] = None


class ContentReviewCreate(ContentReviewBase):
    course_id: int


class ContentReviewRead(ContentReviewBase):
    id: int
    course_id: int
    reviewed_by: int
    reviewed_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Lesson with versions (for course workspace syllabus)
# ---------------------------------------------------------------------------

class LessonWithVersions(BaseModel):
    id: int
    topic_id: int
    title: str
    content: Optional[str]
    content_type: str
    order_index: int
    estimated_minutes: Optional[int]
    is_published: bool
    created_at: datetime
    updated_at: datetime
    versions: List[LessonVersionRead] = []

    class Config:
        from_attributes = True
