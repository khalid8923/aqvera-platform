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
    """Persistent learning identity and long-term objectives for a student.

    Extended to capture the full academic onboarding profile: education level,
    institution, faculty, department, subjects, interests, goals, difficulties,
    language and explanation preferences, teaching interaction, study habits,
    and onboarding completion state. Legacy fields are preserved for backward
    compatibility; new onboarding data uses the structured fields below.
    """

    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    # --- Legacy fields (preserved for backward compatibility) ---
    learning_goals: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    academic_interests: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    study_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    preferred_teaching_language: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    language_proficiency: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    long_term_objectives: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active_courses: Mapped[Optional[list[int]]] = mapped_column(JSON, nullable=True)
    # --- Step 1: Education ---
    education_level: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # school | university | postgraduate | independent | other
    country: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    institution_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # university | school | college | other
    institution_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # --- Step 2: Academic Information ---
    faculty: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    academic_year: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    subjects: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    # --- Step 4: Learning Goals (structured, replaces legacy Text field) ---
    learning_goals_list: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    # --- Step 4: Learning Difficulties ---
    learning_difficulties: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    # --- Step 5: Learning Preferences ---
    explanation_preferences: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    teaching_interaction_pref: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # --- Step 6: Study Habits ---
    daily_study_time: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    study_plan_preference: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # --- Onboarding state ---
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    onboarding_step: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    profile_updated_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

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


class AdaptiveSessionPhase(str):
    UNDERSTAND = "understand"
    TEACH = "teach"
    TEST = "test"
    DIAGNOSE = "diagnose"
    ADAPT = "adapt"
    TRACK = "track"


class AdaptiveIssueType(str):
    CONCEPTUAL_MISUNDERSTANDING = "conceptual_misunderstanding"
    INCORRECT_FORMULA = "incorrect_formula"
    INCORRECT_PROCEDURE = "incorrect_procedure"
    CALCULATION_MISTAKE = "calculation_mistake"
    MISSING_PREREQUISITE = "missing_prerequisite"
    PARTIAL_UNDERSTANDING = "partial_understanding"
    CORRECT_UNDERSTANDING = "correct_understanding"


class AdaptiveSession(Base):
    """An adaptive teaching loop session for a student on a specific topic.

    Tracks the Understand → Teach → Test → Diagnose → Adapt → Track cycle.
    All state is derived from actual assessment evidence and retrieved sources.
    """

    __tablename__ = "adaptive_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=True, index=True
    )
    lesson_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=True, index=True
    )
    topic_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=True, index=True
    )
    current_phase: Mapped[str] = mapped_column(
        String(32), default=AdaptiveSessionPhase.UNDERSTAND, nullable=False
    )
    current_question_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    diagnosis: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    diagnosis_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    adaptation_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_adaptations: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    mode: Mapped[str] = mapped_column(String(32), default="standard", nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[Optional[DateTime]] = mapped_column(DateTime(timezone=True), nullable=True)
    session_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User")
    course = relationship("Course")
    lesson = relationship("Lesson")
    topic = relationship("Topic")
    questions = relationship("ComprehensionQuestion", back_populates="session", cascade="all, delete-orphan")
    diagnoses = relationship("DiagnosisResult", back_populates="session", cascade="all, delete-orphan")


class ComprehensionQuestion(Base):
    """A comprehension question within an adaptive teaching session.

    Questions are either verified assessment questions reused for practice,
    or AI-generated questions grounded in retrieved academic evidence.
    """

    __tablename__ = "comprehension_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("adaptive_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessment_question_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("assessment_questions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # multiple_choice | true_false | short_answer | numerical
    options: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    correct_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rubric: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    source_evidence_ids: Mapped[Optional[list[int]]] = mapped_column(JSON, nullable=True)
    points: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mastery_recorded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    session = relationship("AdaptiveSession", back_populates="questions")
    assessment_question = relationship("AssessmentQuestion")


class DiagnosisResult(Base):
    """The diagnosis of a student's answer in an adaptive teaching session.

    Identifies the likely problem type and recommends the next teaching action.
    """

    __tablename__ = "diagnosis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("adaptive_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("comprehension_questions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    answer_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_correct: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    is_partial: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    issue_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommended_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_grounded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attempt_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("assessment_attempts.id", ondelete="SET NULL"), nullable=True, index=True
    )

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    session = relationship("AdaptiveSession", back_populates="diagnoses")
    question = relationship("ComprehensionQuestion")
    attempt = relationship("AssessmentAttempt")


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
