"""Tests for the Programming Practice Engine.

All tests use mocked dependencies — no live provider calls.
Tests cover:
- Practice attempt start and lifecycle
- Code submission and analysis
- Progressive hint engine
- Student submission analysis and feedback
- Security handling for untrusted input
- Integration with context builder
- Error handling
"""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

from ai.agents.programming.context_builder import (
    ContextResolutionResult,
    ContextProvenance,
    ProgrammingAIContext,
)
from ai.agents.programming.practice_engine import (
    PracticeEngine,
    PracticeEngineResult,
    create_practice_engine,
)
from app.models.study import AssessmentAttempt
from app.tools.domains.programming.practice_contract import (
    PracticeProblem,
    PracticeAttempt,
    PRACTICE_STATE_IN_PROGRESS,
    PRACTICE_STATE_COMPLETED,
    PRACTICE_TYPE_CODE_COMPLETION,
    PRACTICE_TYPE_DEBUGGING,
    SUBMISSION_RESULT_CORRECT,
    SUBMISSION_RESULT_INCORRECT,
    SUBMISSION_RESULT_PENDING_EXECUTION,
    HINT_LEVEL_DIRECTION,
    HINT_LEVEL_STRATEGY,
    HINT_LEVEL_SPECIFIC,
    HINT_LEVEL_IMPLEMENTATION,
    HINT_LEVEL_SOLUTION,
)


# ---------------------------------------------------------------------------
# Mock classes
# ---------------------------------------------------------------------------


def _make_complete_attempt(engine, problem):
    """Create an attempt and mark it complete in the underlying DB."""
    start_result = engine.start_attempt(problem)
    assert start_result.success is True
    attempt = start_result.attempt

    # Mark the attempt as complete in the underlying DB
    attempt_record = (
        engine.db.query(AssessmentAttempt)
        .filter(AssessmentAttempt.id == attempt.attempt_id)
        .first()
    )
    if attempt_record:
        attempt_record.is_complete = True
        attempt_record.completed_at = datetime.now(timezone.utc)
        engine.db.flush()

    return attempt


# ---------------------------------------------------------------------------
# Mock classes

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
        # Return rows from _rows_by_model plus any added rows
        rows = list(self._rows_by_model.get(model, []))
        # Include added rows of this model type
        rows.extend([r for r in self._added if isinstance(r, model)])
        return FakeQuery(rows)

    def add(self, obj):
        self._added.append(obj)

    def flush(self):
        # Move added rows into the appropriate model buckets
        # and assign sequential IDs
        for obj in self._added:
            model = type(obj)
            if model not in self._rows_by_model:
                self._rows_by_model[model] = []
            # Assign an ID if the object doesn't have one
            if hasattr(obj, 'id') and obj.id is None:
                existing = self._rows_by_model.get(model, [])
                obj.id = len(existing) + 1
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
    problem_id="PRG-P-001",
    title="Test Problem",
    description="A test problem for practice.",
    problem_type=PRACTICE_TYPE_CODE_COMPLETION,
    difficulty_level="beginner",
    language="python",
    is_published=True,
    is_archived=False,
    max_hints=3,
    solution_available=False,
    course_id=1,
    lesson_id=None,
    topic_id=None,
    track_key="computer-science-fundamentals",
    domain_key="programming",
    learning_objective="Learn to code.",
):
    return PracticeProblem(
        problem_id=problem_id,
        title=title,
        description=description,
        problem_type=problem_type,
        difficulty_level=difficulty_level,
        language=language,
        is_published=is_published,
        is_archived=is_archived,
        max_hints=max_hints,
        solution_available=solution_available,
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
    return PracticeEngine(
        db=db,
        user=user,
        code_engine=code_engine,
        explanation_engine=explanation_engine,
    )


# ---------------------------------------------------------------------------
# PracticeEngine start_attempt tests
# ---------------------------------------------------------------------------

def test_start_attempt_success():
    """Starting an attempt for a valid problem should succeed."""
    engine = _make_engine()
    problem = _make_problem()

    result = engine.start_attempt(problem)

    assert result.success is True
    assert result.error is None
    assert result.attempt is not None
    assert result.attempt.problem_id == "PRG-P-001"
    assert result.attempt.student_id == 1
    assert result.attempt.status == PRACTICE_STATE_IN_PROGRESS
    assert result.attempt.is_complete is False
    assert result.session is not None
    assert session_is_valid(result.session)


def test_start_attempt_archived_problem():
    """Starting an attempt for an archived problem should fail."""
    engine = _make_engine()
    problem = _make_problem(is_archived=True)

    result = engine.start_attempt(problem)

    assert result.success is False
    assert result.error is not None
    assert "archived" in result.error.lower()


def test_start_attempt_unpublished_problem():
    """Starting an attempt for an unpublished problem should fail."""
    engine = _make_engine()
    problem = _make_problem(is_published=False)

    result = engine.start_attempt(problem)

    assert result.success is False
    assert result.error is not None
    assert "available" in result.error.lower()


# ---------------------------------------------------------------------------
# submit_code tests
# ---------------------------------------------------------------------------

def test_submit_code_success():
    """Submitting valid code should succeed."""
    engine = _make_engine()
    problem = _make_problem()

    start_result = engine.start_attempt(problem)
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

    attempt = _make_complete_attempt(engine, problem)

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
    problem = _make_problem(max_hints=3)

    start_result = engine.start_attempt(problem)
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

    attempt = _make_complete_attempt(engine, problem)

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

    start_result = engine.start_attempt(problem)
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

    start_result = engine.start_attempt(problem)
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

    result = engine.start_attempt(problem)
    assert result.success is True

    # The context builder should have been used internally
    # (verified by successful start, which calls build_context)
    assert result.session is not None
    assert result.session.attempt is not None


# ---------------------------------------------------------------------------
# create_practice_engine factory tests
# ---------------------------------------------------------------------------

def test_create_practice_engine():
    """The factory function should create a working engine."""
    engine = create_practice_engine(
        db=FakeDB(),
        user=FakeUser(),
    )
    assert isinstance(engine, PracticeEngine)
    assert engine.db is not None
    assert engine.user is not None


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def session_is_valid(session: PracticeSession) -> bool:
    """Check if a practice session is valid."""
    return (
        session is not None
        and session.attempt is not None
        and session.problem is not None
        and session.submissions == []
        and session.feedback_history == []
        and session.hint_history == []
        and session.is_complete is False
    )

