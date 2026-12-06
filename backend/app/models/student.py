"""Student intelligence models: learning profile, teaching preferences,
learning memory, misconceptions, and study recommendations.

All records are scoped to the authenticated owning user. No record may be
read or written by another user.
"""

from typing import Optional
from sqlalchemy import String, Text, ForeignKey, Integer, Boolean, DateTime, Float, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class StudentProfile(Base):
    """Persistent learning identity and long-term objectives for a student."""

    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    learning_goals: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    academic_interests: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    study_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # e.g. high_school, undergraduate
    preferred_teaching_language: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    language_proficiency: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # explicitly supplied only
    long_term_objectives: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active_courses: Mapped[Optional[list[int]]] = mapped_column(JSON, nullable=True)  # course ids

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User")


class TeachingPreference(Base):
    """Explicit teaching preferences for a student.

    Explicit preferences always take priority over automatically inferred
    suggestions. Per-conversation overrides never silently change the
    permanent preference.
    """

    __tablename__ = "teaching_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    explanation_depth: Mapped[str] = mapped_column(String(32), default="standard", nullable=False)
    teaching_style: Mapped[str] = mapped_column(String(32), default="step_by_step", nullable=False)
    response_format: Mapped[str] = mapped_column(String(32), default="structured", nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)  # en | ar | mixed
    learning_pace: Mapped[str] = mapped_column(String(32), default="normal", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="adaptive", nullable=False)
    teaching_interaction: Mapped[str] = mapped_column(String(32), default="explain_then_practice", nullable=False)
    per_conversation_overrides: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User")


class MemoryScope(str):
    SHORT_TERM = "short_term"
    COURSE = "course"
    LONG_TERM = "long_term"
    LEARNING_EVENT = "learning_event"


class MemoryRecord(Base):
    """A structured, inspectable, controllable memory record for a student.

    Distinguishes explicit facts (supplied or accepted by the student) from
    inferred patterns (with confidence). Scoped by memory scope.
    """

    __tablename__ = "memory_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scope: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # short_term | course | long_term | learning_event
    course_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True)
    topic_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # where the fact came from
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)  # 0-1 for inferences
    is_explicit: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # student-supplied vs inferred

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User")
    course = relationship("Course")
    topic = relationship("Topic")

    __table_args__ = (
        # Avoid exact duplicate memory records for the same user/scope/content.
    )


class Misconception(Base):
    """A detected student misconception, with evidence and remediation.

    Never labels the student; only describes a specific concept confusion.
    """

    __tablename__ = "misconceptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True)
    course_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    suggested_remediation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False)  # open | remediated | dismissed
    resolved_at: Mapped[Optional[DateTime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User")
    topic = relationship("Topic")
    course = relationship("Course")


class StudyRecommendation(Base):
    """A next-step recommendation grounded in actual student progress."""

    __tablename__ = "study_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True)
    topic_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True)
    type: Mapped[str] = mapped_column(String(32), nullable=False)  # review_prerequisite | practice_weak | complete_lesson | diagnostic | revise_stale | advance
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)  # low | medium | high
    suggested_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)  # active | dismissed | completed
    dismissed_at: Mapped[Optional[DateTime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User")
    course = relationship("Course")
    topic = relationship("Topic")


class ProviderUsage(Base):
    """Audit record of AI provider usage (cost/token accounting, no secrets)."""

    __tablename__ = "provider_usage"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(128), nullable=False)
    task_type: Mapped[str] = mapped_column(String(32), nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = relationship("User")
