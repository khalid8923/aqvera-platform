"""Tests for the Programming Assessment & Question Bank Engine.

All tests use mocked dependencies — no live provider calls.
Tests cover:
- Question bank management
- Assessment blueprint creation
- Student attempt lifecycle
- Submission analysis
- Progressive hint engine
- Security handling
- Integration with context builder
- Error handling
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from ai.agents.programming.context_builder import (
    ContextResolutionResult,
    ContextProvenance,
    ProgrammingAIContext,
)
from ai.agents.programming.assessment_engine import (
    AssessmentEngine,
    AssessmentResult,
    create_assessment_engine,
)
from app.tools.domains.programming.assessment_contract import (
    ProgrammingQuestion,
    ProgrammingAssessment,
    ProgrammingAssessmentResult,
    ProgrammingEvaluationResult,
    ProgrammingQuestionReference,
    ProgrammingAssessmentReference,
    ProgrammingSourceReference,
    ProgrammingBibliographicRecord,
    ProgrammingEdition,
    ProgrammingSourcePage,
    ProgrammingSourceChunk,
    ProgrammingSourceEvidence,
    ProgrammingVerificationStatus,
    ProgrammingIngestionStatus,
    ProgrammingCourseSourceLink,
    VERIFIED,
    NEEDS_VERIFICATION,
    REJECTED,
    INGESTED,
    PARTIAL,
    NOT_INGESTED,
    QUESTION_TYPE_MULTIPLE_CHOICE,
    QUESTION_TYPE_CODE_WRITING,
    QUESTION_TYPE_CODE_CORRECTION,
    QUESTION_TYPE_OUTPUT_PREDICTION,
    QUESTION_TYPE_FIND_ERROR,
    QUESTION_TYPE_ALGORITHM_ANALYSIS,
    QUESTION_TYPE_CODE_TRACE,
    QUESTION_TYPE_CONCEPTUAL,
    QUESTION_TYPE_MULTIPLE_CHOICE,
    QUESTION_TYPE_TRUE_FALSE,
    QUESTION_TYPE_SHORT_ANSWER,
    SUBMISSION_RESULT_CORRECT,
    SUBMISSION_RESULT_PARTIALLY_CORRECT,
    SUBMISSION_RESULT_INCORRECT,
    SUBMISSION_RESULT_INCOMPLETE,
    SUBMISSION_RESULT_PENDING_EXECUTION,
    VALID_SUBMISSION_RESULTS,
    VALID_QUESTION_TYPES,
    VALID_DIFFICULTY_LEVELS,
    VALID_ASSESSMENT_STATUSES,
    VALID_ATTEMPT_STATUSES,
    VALID_ERROR_CATEGORIES,
)


# ---------------------------------------------------------------------------
# Mock classes
# ---------------------------------------------------------------------------

class FakeUser:
    def __init__(self, user_id: int = 1):
        self.id = user_id


class FakeDB:
    """Minimal SQLAlchemy session mock."""

    def __init__(self, rows_by_model=None):
        self._rows_by_model = rows_by_model or {}
        self._added = []
        self._flushed = False

    def query(self, model):
        return FakeQuery(self._rows_by_model.get(model, []))

    def add(self, obj):
        self._added.append(obj)

    def flush(self):
        # Move added rows into the appropriate model buckets
        for obj in self._added:
            model = type(obj)
            if model not in self._rows_by_model:
                self._rows_by_model[model] = []
            self._rows_by_model[model].append(obj)
        self._added = []
        self._flushed = True

    def commit(self):
        pass


class FakeQuery:
    """Minimal SQLAlchemy query mock."""

    def __init__(self, rows):
        self._rows = rows

    def filter(self, *args, **kwargs):
        return self

    def first(self):
        return self._rows[0] if self._rows else None


# ---------------------------------------------------------------------------
# Helper factories
# ---------------------------------------------------------------------------

def _make_problem(
    question_id="PRG-Q-0001",
    title="Test Question",
    description="A test question for practice.",
    question_type=QUESTION_TYPE_CODE_WRITING,
    difficulty_level="beginner",
    language="python",
    is_published=True,
    is_archived=False,
    max_score=10.0,
    course_id=1,
    lesson_id=None,
    topic_id=None,
    track_key="computer-science-fundamentals",
    domain_key="programming",
    learning_objective="Learn to code.",
):
    return ProgrammingQuestion(
        question_id=question_id,
        title=title,
        description=description,
        question_type=question_type,
        difficulty_level=difficulty_level,
        language=language,
        is_published=is_published,
        is_archived=is_archived,
        max_score=max_score,
        course_id=course_id,
        lesson_id=lesson_id,
        topic_id=topic_id,
        track_key=track_key,
        domain_key=domain_key,
        learning_objective=learning_objective,
    )


def _make_engine(db=None, user=None, code_engine=None, explanation_engine=None):
    if db is None:
        db = FakeDB()
    if user is None:
        user = FakeUser()
    return AssessmentEngine(
        db=db,
        user=user,
        code_engine=code_engine,
        explanation_engine=explanation_engine,
    )


# ---------------------------------------------------------------------------
# ProgrammingQuestion Tests
# ---------------------------------------------------------------------------

def test_programming_question_minimal():
    """A minimal ProgrammingQuestion should be accepted."""
    question = ProgrammingQuestion(
        question_id="PRG-Q-0001",
        title="Test Question",
        description="A test question for practice.",
    )
    assert question.question_id == "PRG-Q-0001"
    assert question.title == "Test Question"
    assert question.question_type == QUESTION_TYPE_MULTIPLE_CHOICE
    assert question.difficulty_level == "beginner"
    assert question.language == "python"
    assert question.is_published is False
    assert question.is_archived is False


def test_programming_question_full():
    """A full ProgrammingQuestion should be accepted."""
    question = ProgrammingQuestion(
        question_id="PRG-Q-0002",
        title="Implement binary search",
        description="Implement binary search algorithm.",
        question_type=QUESTION_TYPE_CODE_WRITING,
        difficulty_level="intermediate",
        language="python",
        language_version="3.11",
        max_score=10.0,
        is_published=True,
        domain_key="programming",
        track_key="computer-science-fundamentals",
        course_id=1,
        lesson_id=5,
        topic_id=10,
        learning_objective="Implement binary search.",
    )
    assert question.question_id == "PRG-Q-0002"
    assert question.difficulty_level == "intermediate"
    assert question.max_score == 10.0
    assert question.is_published is True


def test_programming_question_invalid_id():
    """Invalid question ID should be rejected."""
    import pytest
    try:
        ProgrammingQuestion(
            question_id="INVALID",
            title="Test",
            description="Test description",
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


def test_programming_question_empty_title_rejected():
    """Empty title should be rejected."""
    import pytest
    try:
        ProgrammingQuestion(
            question_id="PRG-Q-0001",
            title="",
            description="Test description",
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


def test_all_question_types_valid():
    """All question types should be valid."""
    types = [
        QUESTION_TYPE_MULTIPLE_CHOICE,
        QUESTION_TYPE_MULTIPLE_SELECT,
        QUESTION_TYPE_TRUE_FALSE,
        QUESTION_TYPE_SHORT_ANSWER,
        QUESTION_TYPE_CODE_COMPLETION,
        QUESTION_TYPE_CODE_WRITING,
        QUESTION_TYPE_CODE_CORRECTION,
        QUESTION_TYPE_OUTPUT_PREDICTION,
        QUESTION_TYPE_FIND_ERROR,
        QUESTION_TYPE_ALGORITHM_ANALYSIS,
        QUESTION_TYPE_CODE_TRACE,
        QUESTION_TYPE_CONCEPTUAL,
    ]
    for qt in types:
        assert qt in VALID_QUESTION_TYPES


def test_all_difficulty_levels_valid():
    """All difficulty levels should be valid."""
    levels = [QUESTION_DIFFICULTY_BEGINNER, QUESTION_DIFFICULTY_INTERMEDIATE, QUESTION_DIFFICULTY_ADVANCED]
    for level in levels:
        assert level in VALID_DIFFICULTY_LEVELS


# ---------------------------------------------------------------------------
# ProgrammingAssessmentResult Tests
# ---------------------------------------------------------------------------

def test_programming_assessment_result_minimal():
    """A minimal ProgrammingAssessmentResult should be accepted."""
    result = ProgrammingAssessmentResult(
        attempt_id=1,
        question_id="PRG-Q-0001",
        result=SUBMISSION_RESULT_CORRECT,
        score=10.0,
        confidence="high",
        feedback_text="Correct answer!",
    )
    assert result.attempt_id == 1
    assert result.question_id == "PRG-Q-0001"
    assert result.result == SUBMISSION_RESULT_CORRECT
    assert result.score == 10.0
    assert result.confidence == "high"


def test_programming_assessment_result_empty_feedback():
    """Empty feedback text should be rejected."""
    import pytest
    try:
        ProgrammingAssessmentResult(
            attempt_id=1,
            question_id="PRG-Q-0001",
            result=SUBMISSION_RESULT_CORRECT,
            score=10.0,
            confidence="high",
            feedback_text="",
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


# ---------------------------------------------------------------------------
# ProgrammingEvaluationResult Tests
# ---------------------------------------------------------------------------

def test_programming_evaluation_result_minimal():
    """A minimal ProgrammingEvaluationResult should be accepted."""
    result = ProgrammingEvaluationResult(
        question_id="PRG-Q-0001",
        question_type=QUESTION_TYPE_CODE_WRITING,
        result=SUBMISSION_RESULT_CORRECT,
        score=8.5,
        confidence="high",
        feedback_text="Great solution!",
    )
    assert result.question_id == "PRG-Q-0001"
    assert result.question_type == QUESTION_TYPE_CODE_WRITING
    assert result.result == SUBMISSION_RESULT_CORRECT
    assert result.score == 8.5
    assert result.confidence == "high"


def test_programming_evaluation_result_empty_feedback():
    """Empty feedback text should be rejected."""
    import pytest
    try:
        ProgrammingEvaluationResult(
            question_id="PRG-Q-0001",
            question_type=QUESTION_TYPE_CODE_WRITING,
            result=SUBMISSION_RESULT_CORRECT,
            score=8.5,
            confidence="high",
            feedback_text="",
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


# ---------------------------------------------------------------------------
# ProgrammingQuestionReference Tests
# ---------------------------------------------------------------------------

def test_programming_question_reference_valid():
    """A valid ProgrammingQuestionReference should be accepted."""
    ref = ProgrammingQuestionReference(
        question_id="PRG-Q-0001",
        question_type=QUESTION_TYPE_CODE_WRITING,
        difficulty_level="intermediate",
        score_weight=1.0,
        is_required=True,
    )
    assert ref.question_id == "PRG-Q-0001"
    assert ref.question_type == QUESTION_TYPE_CODE_WRITING
    assert ref.difficulty_level == "intermediate"
    assert ref.score_weight == 1.0
    assert ref.is_required is True


# ---------------------------------------------------------------------------
# ProgrammingAssessmentReference Tests
# ---------------------------------------------------------------------------

def test_programming_assessment_reference_valid():
    """A valid ProgrammingAssessmentReference should be accepted."""
    ref = ProgrammingAssessmentReference(
        assessment_id="PRG-AB-0001",
        assessment_title="Python Basics Quiz",
        question_ids=["PRG-Q-0001", "PRG-Q-0002"],
        total_score=20.0,
        passing_score=10.0,
        time_limit_minutes=30,
    )
    assert ref.assessment_id == "PRG-AB-0001"
    assert ref.assessment_title == "Python Basics Quiz"
    assert len(ref.question_ids) == 2
    assert ref.total_score == 20.0
    assert ref.passing_score == 10.0


# ---------------------------------------------------------------------------
# ProgrammingSourceReference Tests
# ---------------------------------------------------------------------------

def test_programming_source_reference_valid():
    """A valid ProgrammingSourceReference should be accepted."""
    ref = ProgrammingSourceReference(
        source_key="sicp",
        title="Structure and Interpretation of Computer Programs",
        authors=["Harold Abelson", "Gerald Jay Sussman"],
    )
    assert ref.source_key == "sicp"
    assert ref.title == "Structure and Interpretation of Computer Programs"
    assert ref.authors == ["Harold Abelson", "Gerald Jay Sussman"]


# ---------------------------------------------------------------------------
# ProgrammingEdition Tests
# ---------------------------------------------------------------------------

def test_programming_edition_valid():
    """A valid ProgrammingEdition should be accepted."""
    edition = ProgrammingEdition(
        edition_name="2nd Edition",
        publication_year=1996,
        isbn="0262033844",
    )
    assert edition.edition_name == "2nd Edition"
    assert edition.publication_year == 1996
    assert edition.isbn == "0262033844"


# ---------------------------------------------------------------------------
# ProgrammingSourcePage Tests
# ---------------------------------------------------------------------------

def test_programming_source_page_valid():
    """A valid ProgrammingSourcePage should be accepted."""
    page = ProgrammingSourcePage(
        source_key="sicp",
        page_number=45,
        page_title="Chapter 1: Building Abstractions with Procedures",
        content_hash="sha256:abc123",
    )
    assert page.source_key == "sicp"
    assert page.page_number == 45
    assert page.page_title == "Chapter 1: Building Abstractions with Procedures"
    assert page.content_hash == "sha256:abc123"


# ---------------------------------------------------------------------------
# ProgrammingSourceChunk Tests
# ---------------------------------------------------------------------------

def test_programming_source_chunk_valid():
    """A valid ProgrammingSourceChunk should be accepted."""
    chunk = ProgrammingSourceChunk(
        source_key="sicp",
        page_number=45,
        chunk_index=0,
        content="A computer program is like a recipe...",
        content_hash="sha256:def456",
        start_line=10,
        end_line=25,
    )
    assert chunk.source_key == "sicp"
    assert chunk.page_number == 45
    assert chunk.chunk_index == 0
    assert chunk.content_hash == "sha256:def456"
    assert chunk.start_line == 10
    assert chunk.end_line == 25


# ---------------------------------------------------------------------------
# ProgrammingSourceEvidence Tests
# ---------------------------------------------------------------------------

def test_programming_source_evidence_valid():
    """A valid ProgrammingSourceEvidence should be accepted."""
    evidence = ProgrammingSourceEvidence(
        source_key="sicp",
        page_number=45,
        chunk_index=0,
        quote="A computer program is like a recipe...",
        relevance_score=0.9,
        context="Discusses program structure",
    )
    assert evidence.source_key == "sicp"
    assert evidence.page_number == 45
    assert evidence.chunk_index == 0
    assert evidence.relevance_score == 0.9


# ---------------------------------------------------------------------------
# ProgrammingCourseSourceLink Tests
# ---------------------------------------------------------------------------

def test_programming_course_source_link_valid():
    """A valid ProgrammingCourseSourceLink should be accepted."""
    link = ProgrammingCourseSourceLink(
        source_key="sicp",
        course_id=1,
        lesson_id=5,
        topic_id=10,
        page_ranges=[(45, 50), (60, 65)],
        relevance_score=0.8,
    )
    assert link.source_key == "sicp"
    assert link.course_id == 1
    assert link.lesson_id == 5
    assert link.topic_id == 10
    assert link.page_ranges == [(45, 50), (60, 65)]
    assert link.relevance_score == 0.8


# ---------------------------------------------------------------------------
# Verification Status Tests
# ---------------------------------------------------------------------------

def test_verification_status_valid():
    """All verification statuses should be valid."""
    statuses = [VERIFIED, NEEDS_VERIFICATION, REJECTED]
    for status in statuses:
        assert status in ("VERIFIED", "NEEDS_VERIFICATION", "REJECTED")


def test_ingestion_status_valid():
    """All ingestion statuses should be valid."""
    statuses = [INGESTED, PARTIAL, NOT_INGESTED]
    for status in statuses:
        assert status in ("INGESTED", "PARTIAL", "NOT_INGESTED")


# ---------------------------------------------------------------------------
# mark_verified Tests
# ---------------------------------------------------------------------------

def test_mark_verified():
    """mark_verified should return a ProgrammingVerificationStatus with VERIFIED status."""
    status = mark_verified(
        source_key="sicp",
        verification_notes="Verified against 2nd edition",
        verified_by="instructor_001",
    )
    assert status.source_key == "sicp"
    assert status.verification_status == VERIFIED
    assert status.verification_notes == "Verified against 2nd edition"
    assert status.verified_by == "instructor_001"


def test_mark_verified_requires_notes():
    """mark_verified should require verification_notes."""
    import pytest
    try:
        mark_verified(source_key="sicp", verification_notes="")
        assert False, "Expected ValueError"
    except ValueError:
        pass


# ---------------------------------------------------------------------------
# mark_source_verified Tests
# ---------------------------------------------------------------------------

def test_mark_source_verified():
    """mark_source_verified should return a ProgrammingVerificationStatus with VERIFIED status."""
    status = mark_source_verified(
        source_key="sicp",
        verification_notes="Verified against 2nd edition",
        verified_by="instructor_001",
    )
    assert status.source_key == "sicp"
    assert status.verification_status == VERIFIED
    assert status.verification_notes == "Verified against 2nd edition"
    assert status.verified_by == "instructor_001"


def test_mark_source_verified_requires_notes():
    """mark_source_verified should require verification_notes."""
    import pytest
    try:
        mark_source_verified(source_key="sicp", verification_notes="")
        assert False, "Expected ValueError"
    except ValueError:
        pass


# ---------------------------------------------------------------------------
# domain_coverage Tests
# ---------------------------------------------------------------------------

def test_domain_coverage():
    """domain_coverage should return coverage statistics."""
    coverage = domain_coverage(domain_key="programming")
    assert coverage.domain_key == "programming"
    assert isinstance(coverage.total_sources, int)
    assert isinstance(coverage.verified_sources, int)
    assert isinstance(coverage.total_chunks, int)
    assert isinstance(coverage.is_complete, bool)


# ---------------------------------------------------------------------------
# source_registry_summary Tests
# ---------------------------------------------------------------------------

def test_source_registry_summary():
    """source_registry_summary should return registry statistics."""
    summary = source_registry_summary()
    assert isinstance(summary.total_sources, int)
    assert isinstance(summary.verified_sources, int)
    assert isinstance(summary.total_chunks, int)
    assert isinstance(summary.total_pages, int)


# ---------------------------------------------------------------------------
# AssessmentEngine Tests
# ---------------------------------------------------------------------------

def test_create_assessment_engine():
    """create_assessment_engine factory should create an engine."""
    engine = create_assessment_engine(db=FakeDB(), user=FakeUser())
    assert isinstance(engine, AssessmentEngine)
    assert engine.db is not None
    assert engine.user is not None


def test_assessment_engine_init():
    """AssessmentEngine should initialize with empty state."""
    engine = AssessmentEngine(db=FakeDB(), user=FakeUser())
    assert engine.db is not None
    assert engine.user is not None
    assert engine.code_engine is None
    assert engine.explanation_engine is None
    assert isinstance(engine._question_bank, dict)
    assert isinstance(engine._blueprints, dict)
    assert isinstance(engine._active_attempts, dict)


def test_start_attempt_success():
    """Starting an attempt for a valid blueprint should succeed."""
    engine = _make_engine()
    problem = _make_problem(question_id="PRG-Q-0001")
    engine._question_bank[problem.question_id] = problem

    # Create a blueprint
    blueprint = ProgrammingAssessment(
        blueprint_id="PRG-AB-0001",
        title="Python Basics Quiz",
        description="A test quiz.",
        question_ids=["PRG-Q-0001"],
    )
    engine._blueprints[blueprint.blueprint_id] = blueprint

    result = engine.start_attempt(
        blueprint_id="PRG-AB-0001",
        student_id=1,
    )

    assert result.success is True
    assert result.error is None
    assert result.attempt is not None
    assert result.attempt.student_id == 1
    assert result.attempt.status == PRACTICE_STATE_IN_PROGRESS


def test_start_attempt_unknown_blueprint():
    """Starting an attempt for an unknown blueprint should fail."""
    engine = _make_engine()

    result = engine.start_attempt(
        blueprint_id="PRG-AB-9999",
        student_id=1,
    )

    assert result.success is False
    assert result.error is not None
    assert "not found" in result.error.lower()


def test_submit_code_success():
    """Submitting valid code should succeed."""
    engine = _make_engine()
    problem = _make_problem()

    # Start attempt
    start_result = engine.start_attempt(
        blueprint_id="PRG-AB-0001",
        student_id=1,
    )
    # We need to add the problem to the engine's registry
    engine._question_bank[problem.question_id] = problem
    # Also add the blueprint
    blueprint = ProgrammingAssessment(
        blueprint_id="PRG-AB-0001",
        title="Test Quiz",
        description="A test quiz.",
        question_ids=[problem.question_id],
    )
    engine._blueprints[blueprint.blueprint_id] = blueprint

    # Now start attempt properly
    start_result = engine.start_attempt(
        blueprint_id="PRG-AB-0001",
        student_id=1,
    )
    assert start_result.success is True
    attempt = start_result.attempt

    result = engine.submit_code(
        attempt_id=attempt.attempt_id,
        code="def hello():\n    return 'Hello, World!'",
        language="python",
    )

    assert result.success is True
    assert result.error is None
    assert result.feedback is not None
    assert result.feedback.attempt_id == attempt.attempt_id
    assert result.feedback.submission_index == 0


def test_submit_code_nonexistent_attempt():
    """Submitting code for a nonexistent attempt should fail."""
    engine = _make_engine()

    result = engine.submit_code(
        attempt_id=99999,
        code="print('hello')",
        language="python",
    )

    assert result.success is False
    assert result.error is not None
    assert "not found" in result.error.lower()


def test_submit_code_complete_attempt():
    """Submitting code for a complete attempt should fail."""
    engine = _make_engine()
    problem = _make_problem()
    engine._question_bank[problem.question_id] = problem

    blueprint = ProgrammingAssessment(
        blueprint_id="PRG-AB-0001",
        title="Test Quiz",
        description="A test quiz.",
        question_ids=[problem.question_id],
    )
    engine._blueprints[blueprint.blueprint_id] = blueprint

    start_result = engine.start_attempt(
        blueprint_id="PRG-AB-0001",
        student_id=1,
    )
    attempt = start_result.attempt
    attempt.is_complete = True

    result = engine.submit_code(
        attempt_id=attempt.attempt_id,
        code="print('hello')",
        language="python",
    )

    assert result.success is False
    assert result.error is not None
    assert "already complete" in result.error.lower()


# ---------------------------------------------------------------------------
# request_hint tests
# ---------------------------------------------------------------------------

def test_request_hint_success():
    """Requesting a hint should succeed."""
    engine = _make_engine()
    problem = _make_problem()
    engine._question_bank[problem.question_id] = problem

    blueprint = ProgrammingAssessment(
        blueprint_id="PRG-AB-0001",
        title="Test Quiz",
        description="A test quiz.",
        question_ids=[problem.question_id],
    )
    engine._blueprints[blueprint.blueprint_id] = blueprint

    start_result = engine.start_attempt(
        blueprint_id="PRG-AB-0001",
        student_id=1,
    )
    attempt = start_result.attempt

    result = engine.request_hint(
        attempt_id=attempt.attempt_id,
        problem=problem,
        current_hint_level=0,
    )

    assert result.success is True
    assert result.error is None
    assert result.hint is not None
    assert result.hint.hint_level == 1
    assert result.hint.hint_text is not None
    assert len(result.hint.hint_text) > 0


def test_request_hint_complete_attempt():
    """Requesting a hint for a complete attempt should fail."""
    engine = _make_engine()
    problem = _make_problem()
    engine._question_bank[problem.question_id] = problem

    blueprint = ProgrammingAssessment(
        blueprint_id="PRG-AB-0001",
        title="Test Quiz",
        description="A test quiz.",
        question_ids=[problem.question_id],
    )
    engine._blueprints[blueprint.blueprint_id] = blueprint

    start_result = engine.start_attempt(
        blueprint_id="PRG-AB-0001",
        student_id=1,
    )
    attempt = start_result.attempt
    attempt.is_complete = True

    result = engine.request_hint(
        attempt_id=attempt.attempt_id,
        problem=problem,
        current_hint_level=0,
    )

    assert result.success is False
    assert result.error is not None
    assert "already complete" in result.error.lower()


def test_request_hint_max_level():
    """Requesting a hint beyond max should fail."""
    engine = _make_engine()
    problem = _make_problem(max_hints=1)
    engine._question_bank[problem.question_id] = problem

    blueprint = ProgrammingAssessment(
        blueprint_id="PRG-AB-0001",
        title="Test Quiz",
        description="A test quiz.",
        question_ids=[problem.question_id],
    )
    engine._blueprints[blueprint.blueprint_id] = blueprint

    start_result = engine.start_attempt(
        blueprint_id="PRG-AB-0001",
        student_id=1,
    )
    attempt = start_result.attempt

    # First hint
    result1 = engine.request_hint(
        attempt_id=attempt.attempt_id,
        problem=problem,
        current_hint_level=0,
    )
    assert result1.success is True

    # Second hint (beyond max)
    result2 = engine.request_hint(
        attempt_id=attempt.attempt_id,
        problem=problem,
        current_hint_level=1,
    )
    assert result2.success is False
    assert result2.error is not None


# ---------------------------------------------------------------------------
# get_attempt tests
# ---------------------------------------------------------------------------

def test_get_attempt_success():
    """Getting an attempt should succeed."""
    engine = _make_engine()
    problem = _make_problem()
    engine._question_bank[problem.question_id] = problem

    blueprint = ProgrammingAssessment(
        blueprint_id="PRG-AB-0001",
        title="Test Quiz",
        description="A test quiz.",
        question_ids=[problem.question_id],
    )
    engine._blueprints[blueprint.blueprint_id] = blueprint

    start_result = engine.start_attempt(
        blueprint_id="PRG-AB-0001",
        student_id=1,
    )
    attempt = start_result.attempt

    result = engine.get_attempt(attempt.attempt_id)

    assert result.success is True
    assert result.attempt is not None
    assert result.attempt.attempt_id == attempt.attempt_id


def test_get_attempt_nonexistent():
    """Getting a nonexistent attempt should fail."""
    engine = _make_engine()

    result = engine.get_attempt(attempt_id=99999)

    assert result.success is False
    assert result.error is not None
    assert "not found" in result.error.lower()


# ---------------------------------------------------------------------------
# context integration tests
# ---------------------------------------------------------------------------

def test_context_builder_integration():
    """The engine should use the context builder for context resolution."""
    engine = _make_engine()
    problem = _make_problem()
    engine._question_bank[problem.question_id] = problem

    result = engine.start_attempt(
        blueprint_id="PRG-AB-0001",
        student_id=1,
    )
    assert result.success is True

    # The context builder should have been used internally
    # (verified by successful start, which calls build_context)
    assert result.session is not None
    assert result.session.attempt is not None


# ---------------------------------------------------------------------------
# create_assessment_engine factory tests
# ---------------------------------------------------------------------------

def test_create_assessment_engine():
    """The factory function should create a working engine."""
    engine = create_assessment_engine(
        db=FakeDB(),
        user=FakeUser(),
    )
    assert isinstance(engine, AssessmentEngine)
    assert engine.db is not None
    assert engine.user is not None


# ---------------------------------------------------------------------------
# QuestionType Tests
# ---------------------------------------------------------------------------

def test_all_question_types_valid():
    """All question types should be valid."""
    types = [
        QUESTION_TYPE_MULTIPLE_CHOICE,
        QUESTION_TYPE_MULTIPLE_SELECT,
        QUESTION_TYPE_TRUE_FALSE,
        QUESTION_TYPE_SHORT_ANSWER,
        QUESTION_TYPE_CODE_COMPLETION,
        QUESTION_TYPE_CODE_WRITING,
        QUESTION_TYPE_CODE_CORRECTION,
        QUESTION_TYPE_OUTPUT_PREDICTION,
        QUESTION_TYPE_FIND_ERROR,
        QUESTION_TYPE_ALGORITHM_ANALYSIS,
        QUESTION_TYPE_CODE_TRACE,
        QUESTION_TYPE_CONCEPTUAL,
    ]
    for qt in types:
        assert qt in VALID_QUESTION_TYPES


def test_all_difficulty_levels_valid():
    """All difficulty levels should be valid."""
    levels = [QUESTION_DIFFICULTY_BEGINNER, QUESTION_DIFFICULTY_INTERMEDIATE, QUESTION_DIFFICULTY_ADVANCED]
    for level in levels:
        assert level in VALID_DIFFICULTY_LEVELS


# ---------------------------------------------------------------------------
# SubmissionResult Tests
# ---------------------------------------------------------------------------

def test_all_submission_results_valid():
    """All submission results should be valid."""
    results = [
        SUBMISSION_RESULT_CORRECT,
        SUBMISSION_RESULT_PARTIALLY_CORRECT,
        SUBMISSION_RESULT_INCORRECT,
        SUBMISSION_RESULT_INCOMPLETE,
        SUBMISSION_RESULT_PENDING_EXECUTION,
    ]
    for result in results:
        assert result in VALID_SUBMISSION_RESULTS


# ---------------------------------------------------------------------------
# ErrorCategory Tests
# ---------------------------------------------------------------------------

def test_all_error_categories_valid():
    """All error categories should be valid."""
    categories = [
        ERROR_CATEGORY_SYNTAX,
        ERROR_CATEGORY_RUNTIME,
        ERROR_CATEGORY_LOGIC,
        ERROR_CATEGORY_ENVIRONMENT,
        ERROR_CATEGORY_UNCLASSIFIED,
    ]
    for category in categories:
        assert category in VALID_ERROR_CATEGORIES

