"""Content Studio models: versioned lessons, learning objectives, prerequisites,
AI generation drafts, quality-assurance validation records, visual content, and
review/approval workflow.

All models are additive to the existing course/study/academic architecture. No
existing table is modified; student attempts, progress, and assessment results
are preserved through explicit versioning relationships.
"""

from typing import Optional, List
from datetime import datetime
from sqlalchemy import (
    String, Boolean, Text, ForeignKey, Integer, UniqueConstraint,
    DateTime, func, Float, JSON, Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base
from app.models.course import User, Course, Lesson


class LessonVersion(Base):
    """An immutable snapshot of a lesson's content at a given workflow state.

    Workflow states: draft | review | approved | published | archived.
    Only one version per lesson may be ``published`` at a time. Published
    versions are what students see; draft/review/approved versions are
    instructor-facing until explicitly published.
    """

    __tablename__ = "lesson_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lesson_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(64), nullable=False)  # e.g. "v1.0"
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_type: Mapped[str] = mapped_column(String(32), default="text", nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    state: Mapped[str] = mapped_column(
        String(32), default="draft", nullable=False, index=True
    )  # draft | review | approved | published | archived
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ai_provider: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    ai_model: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    generated_draft_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("content_generation_drafts.id", ondelete="SET NULL"), nullable=True
    )
    change_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    lesson: Mapped["Lesson"] = relationship("Lesson", back_populates="versions")
    creator: Mapped[Optional["User"]] = relationship("User")
    generation_draft: Mapped[Optional["ContentGenerationDraft"]] = relationship(
        "ContentGenerationDraft", uselist=False,
        foreign_keys="[LessonVersion.generated_draft_id]",
    )

    __table_args__ = (
        UniqueConstraint("lesson_id", "version_label", name="uq_lesson_versions_lesson_label"),
        Index("ix_lesson_versions_lesson_state", "lesson_id", "state"),
    )


class LearningObjective(Base):
    """A structured learning objective for a course or lesson.

    Each objective has a stable code (e.g. "LO-1"), a human-readable statement,
    an optional Bloom's taxonomy level, and links to the content it describes.
    Objectives drive prerequisite mapping, QA coverage checks, and mastery
    recommendations.
    """

    __tablename__ = "learning_objectives"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lesson_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True, index=True
    )
    code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # e.g. "LO-1"
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    bloom_level: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # remember | understand | apply | analyze | evaluate | create
    difficulty: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)  # beginner | intermediate | advanced
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_core: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    course: Mapped["Course"] = relationship("Course")
    lesson: Mapped[Optional["Lesson"]] = relationship("Lesson")

    __table_args__ = (
        UniqueConstraint("course_id", "code", name="uq_learning_objectives_course_code"),
        Index("ix_learning_objectives_course_lesson", "course_id", "lesson_id"),
    )


class LessonPrerequisite(Base):
    """A prerequisite relationship: ``prerequisite_lesson_id`` must be mastered
    before ``lesson_id``. Drives adaptive recommendations and curriculum
    consistency checks.
    """

    __tablename__ = "lesson_prerequisites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lesson_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    prerequisite_lesson_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_type: Mapped[str] = mapped_column(
        String(32), default="required", nullable=False
    )  # required | recommended

    course: Mapped["Course"] = relationship("Course")
    lesson: Mapped["Lesson"] = relationship("Lesson", foreign_keys=[lesson_id])
    prerequisite_lesson: Mapped["Lesson"] = relationship(
        "Lesson", foreign_keys=[prerequisite_lesson_id]
    )

    __table_args__ = (
        UniqueConstraint(
            "lesson_id", "prerequisite_lesson_id", name="uq_lesson_prerequisites_pair"
        ),
    )


class ContentGenerationDraft(Base):
    """An AI-generated draft awaiting instructor review before publication.

    Generated content is never published automatically. It remains a draft
    until an instructor explicitly approves it and creates/promotes a
    LessonVersion. This enforces human-in-the-loop academic review.
    """

    __tablename__ = "content_generation_drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lesson_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True, index=True
    )
    generated_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)  # mock | live-provider
    model: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)  # lesson | example | quiz | summary | flashcard | visual_spec
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)  # generated draft text / JSON spec
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # why the AI produced this
    source_refs: Mapped[Optional[List[dict]]] = mapped_column(JSON, nullable=True)  # [{source_key, excerpt, page}]
    status: Mapped[str] = mapped_column(
        String(32), default="pending_review", nullable=False, index=True
    )  # pending_review | approved | rejected | superseded
    reviewed_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    review_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    promoted_version_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lesson_versions.id", ondelete="SET NULL"), nullable=True
    )
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    course: Mapped["Course"] = relationship("Course")
    lesson: Mapped[Optional["Lesson"]] = relationship("Lesson")
    generator: Mapped["User"] = relationship("User", foreign_keys=[generated_by_user_id])
    reviewer: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by])
    promoted_version: Mapped[Optional["LessonVersion"]] = relationship(
        "LessonVersion", foreign_keys="[ContentGenerationDraft.promoted_version_id]",
    )

    __table_args__ = (
        Index("ix_content_generation_drafts_course_status", "course_id", "status"),
    )


class ContentValidationRecord(Base):
    """Deterministic quality-assurance validation of a lesson version or draft.

    Checks are deterministic where possible (objective coverage, citation
    integrity, duplicate questions, answer-key correctness, difficulty
    distribution). AI-based review is explicitly flagged as automated
    assistance, not accreditation.
    """

    __tablename__ = "content_validation_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lesson_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True, index=True
    )
    lesson_version_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lesson_versions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    validated_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    validation_type: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True
    )  # deterministic | ai_assisted | hybrid
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # 0-100
    checks: Mapped[Optional[List[dict]]] = mapped_column(JSON, nullable=True)  # per-check results
    findings: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # human-readable summary
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    course: Mapped["Course"] = relationship("Course")
    lesson: Mapped[Optional["Lesson"]] = relationship("Lesson")
    lesson_version: Mapped[Optional["LessonVersion"]] = relationship("LessonVersion")
    validator: Mapped[Optional["User"]] = relationship("User")


class VisualContent(Base):
    """A visual learning artifact linked to a lesson and learning objective.

    Prefers editable structured specifications (diagram data, chart config,
    animation steps) over static images so the content remains correctable
    and interactive.
    """

    __tablename__ = "visual_content"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lesson_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    objective_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("learning_objectives.id", ondelete="SET NULL"), nullable=True, index=True
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # diagram | chart | concept_map | process | code_example | interactive_spec
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    spec: Mapped[dict] = mapped_column(JSON, nullable=False)  # structured editable spec
    alt_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    render_hints: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    course: Mapped["Course"] = relationship("Course")
    lesson: Mapped["Lesson"] = relationship("Lesson")
    objective: Mapped[Optional["LearningObjective"]] = relationship("LearningObjective")
    creator: Mapped[Optional["User"]] = relationship("User")

    __table_args__ = (
        Index("ix_visual_content_lesson_kind", "lesson_id", "kind"),
    )


class ContentReview(Base):
    """An instructor review / approval decision on a lesson version or draft.

    Provides the audit trail for who approved what content and when, so
    publication decisions are traceable.
    """

    __tablename__ = "content_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lesson_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True, index=True
    )
    lesson_version_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lesson_versions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    generation_draft_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("content_generation_drafts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    reviewed_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False)  # approved | rejected | changes_requested
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    course: Mapped["Course"] = relationship("Course")
    lesson: Mapped[Optional["Lesson"]] = relationship("Lesson")
    lesson_version: Mapped[Optional["LessonVersion"]] = relationship("LessonVersion")
    generation_draft: Mapped[Optional["ContentGenerationDraft"]] = relationship(
        "ContentGenerationDraft"
    )
    reviewer: Mapped["User"] = relationship("User")


# Back-reference on Lesson (additive; does not modify existing columns)
Lesson.versions = relationship(
    "LessonVersion", back_populates="lesson", cascade="all, delete-orphan", order_by="LessonVersion.id.desc()"
)
