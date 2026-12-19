"""Universal adaptive learning models.

Domain-driven academic knowledge architecture:

    academic_domain -> subject -> concept (with prerequisite graph)

plus diagnostic assessment, personalized learning paths (with revision history),
and per-concept student mastery. Every student-scoped row is owned by a user and
may only be read or written by that user.

No provider secrets or student PII beyond the owning user id are stored here.
"""

from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class AcademicDomain(Base):
    """A broad academic field of knowledge (Mathematics, Physics, ...).

    Domains are product catalog entries, not fabricated curricula. A domain is
    considered complete only when it has verified, ingested academic sources
    and authored concept content; coverage is reported honestly via the domain
    service.
    """

    __tablename__ = "academic_domains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    subjects: Mapped[list["Subject"]] = relationship(
        "Subject", back_populates="domain", cascade="all, delete-orphan", order_by="Subject.order_index"
    )


class Subject(Base):
    """A subject / learning area within an academic domain."""

    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    domain_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_domains.id", ondelete="CASCADE"), nullable=False, index=True
    )
    key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    domain: Mapped["AcademicDomain"] = relationship("AcademicDomain", back_populates="subjects")
    concepts: Mapped[list["Concept"]] = relationship(
        "Concept", back_populates="subject", cascade="all, delete-orphan", order_by="Concept.order_index"
    )

    __table_args__ = (
        UniqueConstraint("domain_id", "key", name="uq_subjects_domain_key"),
    )


class Concept(Base):
    """A concept / skill within a subject.

    Concepts carry prerequisite relationships (concept_prerequisites) so the
    adaptive engine can sequence instruction and remediate gaps. The description
    is the learning-objective statement for the concept.
    """

    __tablename__ = "concepts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    subject_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    difficulty_level: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # beginner | intermediate | advanced
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    subject: Mapped["Subject"] = relationship("Subject", back_populates="concepts")
    prerequisites: Mapped[list["ConceptPrerequisite"]] = relationship(
        "ConceptPrerequisite",
        foreign_keys="[ConceptPrerequisite.concept_id]",
        back_populates="concept",
        cascade="all, delete-orphan",
    )
    required_by: Mapped[list["ConceptPrerequisite"]] = relationship(
        "ConceptPrerequisite",
        foreign_keys="[ConceptPrerequisite.prerequisite_concept_id]",
        back_populates="prerequisite_concept",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("subject_id", "key", name="uq_concepts_subject_key"),
        Index("ix_concepts_subject_difficulty", "subject_id", "difficulty_level"),
    )


class ConceptPrerequisite(Base):
    """A prerequisite relationship: prerequisite_concept_id must be mastered
    before concept_id. requirement_type is required | recommended."""

    __tablename__ = "concept_prerequisites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    prerequisite_concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_type: Mapped[str] = mapped_column(String(32), default="required", nullable=False)

    concept: Mapped["Concept"] = relationship(
        "Concept", foreign_keys=[concept_id], back_populates="prerequisites"
    )
    prerequisite_concept: Mapped["Concept"] = relationship(
        "Concept", foreign_keys=[prerequisite_concept_id], back_populates="required_by"
    )

    __table_args__ = (
        UniqueConstraint(
            "concept_id", "prerequisite_concept_id", name="uq_concept_prerequisites_pair"
        ),
    )


# ---------------------------------------------------------------------------
# Diagnostic assessment
# ---------------------------------------------------------------------------


class DiagnosticStatus(str):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class DiagnosticSession(Base):
    """One diagnostic assessment session for a student in a domain."""

    __tablename__ = "diagnostic_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    domain_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_domains.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), default=DiagnosticStatus.IN_PROGRESS, nullable=False, index=True)
    started_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    session_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    domain: Mapped["AcademicDomain"] = relationship("AcademicDomain")
    questions: Mapped[list["DiagnosticQuestion"]] = relationship(
        "DiagnosticQuestion", back_populates="session", cascade="all, delete-orphan"
    )
    answers: Mapped[list["DiagnosticAnswer"]] = relationship(
        "DiagnosticAnswer", back_populates="session", cascade="all, delete-orphan"
    )
    result: Mapped[Optional["DiagnosticResult"]] = relationship(
        "DiagnosticResult", back_populates="session", uselist=False, cascade="all, delete-orphan"
    )


class DiagnosticQuestion(Base):
    """A question presented during a diagnostic session."""

    __tablename__ = "diagnostic_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("diagnostic_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    domain_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_domains.id", ondelete="CASCADE"), nullable=False, index=True
    )
    concept_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(String(32), nullable=False)
    options: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    correct_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rubric: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(32), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    source_evidence_ids: Mapped[Optional[list[int]]] = mapped_column(JSON, nullable=True)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    session: Mapped["DiagnosticSession"] = relationship("DiagnosticSession", back_populates="questions")
    concept: Mapped[Optional["Concept"]] = relationship("Concept")
    answers: Mapped[list["DiagnosticAnswer"]] = relationship(
        "DiagnosticAnswer", back_populates="question", cascade="all, delete-orphan"
    )


class DiagnosticAnswer(Base):
    """A student's answer to one diagnostic question."""

    __tablename__ = "diagnostic_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("diagnostic_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("diagnostic_questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    answer_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    selected_option: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_correct: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    is_partial: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    difficulty_at_time: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    answered_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    session: Mapped["DiagnosticSession"] = relationship("DiagnosticSession", back_populates="answers")
    question: Mapped["DiagnosticQuestion"] = relationship("DiagnosticQuestion", back_populates="answers")


class DiagnosticResult(Base):
    """The persisted outcome of a diagnostic session: diagnosed level and gaps."""

    __tablename__ = "diagnostic_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("diagnostic_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    domain_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_domains.id", ondelete="CASCADE"), nullable=False, index=True
    )
    level: Mapped[str] = mapped_column(String(32), nullable=False)  # beginner | intermediate | advanced
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    strengths: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    weaknesses: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    misconceptions: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    missing_prerequisites: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    concept_levels: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # concept key -> level
    profile_snapshot: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    session: Mapped["DiagnosticSession"] = relationship("DiagnosticSession", back_populates="result")

    __table_args__ = (
        UniqueConstraint("session_id", name="uq_diagnostic_results_session"),
    )


# ---------------------------------------------------------------------------
# Personalized learning paths
# ---------------------------------------------------------------------------


class LearningPathStatus(str):
    ACTIVE = "active"
    COMPLETED = "completed"
    PAUSED = "paused"


class LearningPathStepType(str):
    LEARN = "learn"
    PRACTICE = "practice"
    ASSESS = "assess"
    REVISE = "revise"


class LearningPath(Base):
    """A personalized learning path generated from a diagnostic result."""

    __tablename__ = "learning_paths"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    domain_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_domains.id", ondelete="CASCADE"), nullable=False, index=True
    )
    diagnostic_result_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("diagnostic_results.id", ondelete="SET NULL"), nullable=True, index=True
    )
    starting_level: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=LearningPathStatus.ACTIVE, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    path_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    completed_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    steps: Mapped[list["LearningPathStep"]] = relationship(
        "LearningPathStep", back_populates="path", cascade="all, delete-orphan", order_by="LearningPathStep.order_index"
    )
    revisions: Mapped[list["PathRevision"]] = relationship(
        "PathRevision", back_populates="path", cascade="all, delete-orphan"
    )


class LearningPathStep(Base):
    """One step in a personalized learning path."""

    __tablename__ = "learning_path_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    path_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_paths.id", ondelete="CASCADE"), nullable=False, index=True
    )
    concept_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    subject_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    objective_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("learning_objectives.id", ondelete="SET NULL"), nullable=True, index=True
    )
    lesson_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True, index=True
    )
    step_type: Mapped[str] = mapped_column(String(32), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mastery_required: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    mastery_threshold: Mapped[float] = mapped_column(Float, default=0.70, nullable=False)
    completed_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    path: Mapped["LearningPath"] = relationship("LearningPath", back_populates="steps")
    concept: Mapped[Optional["Concept"]] = relationship("Concept")
    subject: Mapped[Optional["Subject"]] = relationship("Subject")

    __table_args__ = (
        Index("ix_learning_path_steps_path_order", "path_id", "order_index"),
    )


class PathRevision(Base):
    """Immutable revision history for a learning path."""

    __tablename__ = "path_revisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    path_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_paths.id", ondelete="CASCADE"), nullable=False, index=True
    )
    revised_from_step_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("learning_path_steps.id", ondelete="SET NULL"), nullable=True, index=True
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    trigger: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    path: Mapped["LearningPath"] = relationship("LearningPath", back_populates="revisions")


# ---------------------------------------------------------------------------
# Per-concept mastery
# ---------------------------------------------------------------------------


class StudentConceptMastery(Base):
    """Evidence-based mastery estimate for one concept, owned by one student."""

    __tablename__ = "student_concept_mastery"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    estimated_mastery: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    mastery_state: Mapped[str] = mapped_column(
        String(32), default="not_started", nullable=False, index=True
    )
    last_interaction_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint("user_id", "concept_id", name="uq_student_concept_mastery_user_concept"),
    )


# ---------------------------------------------------------------------------
# Track / Specialization
# ---------------------------------------------------------------------------


class Track(Base):
    """A track (specialization) within an academic domain.

    Tracks are coherent programs of study within a domain, e.g. "Web Frontend
    Development" within Programming. They own an ordered set of courses and
    carry catalog status and visibility metadata.

    Tracks are additive to the existing academic_domains -> subjects -> concepts
    hierarchy. No existing table or column is modified.
    """

    __tablename__ = "tracks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    domain_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("academic_domains.id", ondelete="CASCADE"),
        nullable=False,
    )
    key: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="published", nullable=False
    )  # draft | review | approved | published | archived
    difficulty_level: Mapped[Optional[str]] = mapped_column(
        String(32), nullable=True
    )  # beginner | intermediate | advanced
    estimated_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    domain: Mapped["AcademicDomain"] = relationship("AcademicDomain", back_populates="tracks")

    courses: Mapped[list["Course"]] = relationship(
        "Course", back_populates="track", cascade="all, delete-orphan", order_by="Course.title"
    )

    __table_args__ = (
        UniqueConstraint("domain_id", "key", name="uq_tracks_domain_key"),
    )


AcademicDomain.tracks: Mapped[list["Track"]] = relationship(
    "Track", back_populates="domain", cascade="all, delete-orphan", order_by="Track.order_index"
)
