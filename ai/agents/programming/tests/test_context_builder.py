"""Tests for the Programming AI context builder.

All tests use mocked database sessions and users — no live provider calls.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from ai.agents.programming.context_builder import (
    ContextBuilderConfig,
    ContextResolutionResult,
    ContextProvenance,
    ProgrammingAIContext,
    ProgrammingContextBuilder,
    build_programming_ai_context,
    context_to_pydantic,
)
from ai.agents.programming.profiles import get_profile_for_feature


class FakeUser:
    def __init__(self, user_id: int = 1):
        self.id = user_id


class FakeQuery:
    """Minimal SQLAlchemy query mock."""

    def __init__(self, rows):
        self._rows = rows

    def filter(self, *args, **kwargs):
        return self

    def first(self):
        return self._rows[0] if self._rows else None


class FakeSession:
    """Minimal SQLAlchemy session mock."""

    def __init__(self, rows_by_model):
        self._rows_by_model = rows_by_model

    def query(self, model):
        return FakeQuery(self._rows_by_model.get(model, []))


def _make_builder(session, user):
    return ProgrammingContextBuilder(session, user)


# ---------------------------------------------------------------------------
# Context builder tests
# ---------------------------------------------------------------------------


def test_build_context_basic():
    """A minimal context with just question and feature_id should work."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="What is a variable?",
        feature_id="PRG-01",
    )
    assert result.is_valid
    assert result.context.question == "What is a variable?"
    assert result.context.feature_id == "PRG-01"
    assert result.context.domain_key == "programming"
    assert result.context.student_level == "beginner"
    assert result.provenance.domain_resolved is True
    assert result.provenance.track_resolved is False


def test_build_context_with_track():
    """A valid track key should be resolved."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="How do loops work?",
        feature_id="PRG-01",
        track_key="computer-science-fundamentals",
    )
    assert result.is_valid
    assert result.context.track_key == "computer-science-fundamentals"
    assert result.provenance.track_resolved is True


def test_build_context_invalid_track():
    """An unknown track key should produce an error."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="How do loops work?",
        feature_id="PRG-01",
        track_key="nonexistent-track",
    )
    assert not result.is_valid
    assert "Unknown track key" in result.errors[0]


def test_build_context_invalid_feature_id():
    """An invalid feature ID should produce an error."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="How do loops work?",
        feature_id="INVALID",
    )
    assert not result.is_valid
    assert "Invalid feature ID" in result.errors[0]


def test_build_context_empty_question():
    """An empty question should produce an error."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="",
        feature_id="PRG-01",
    )
    assert not result.is_valid
    assert "Question is required" in result.errors[0]


def test_build_context_invalid_mode():
    """An unsupported mode should produce an error."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="How do loops work?",
        feature_id="PRG-01",
        mode="invalid_mode",
    )
    assert not result.is_valid
    assert "Unsupported mode" in result.errors[0]


def test_build_context_with_code():
    """Code snippet should be included in context."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="Explain this code",
        feature_id="PRG-01",
        code_snippet="x = 1 + 2",
    )
    assert result.is_valid
    assert result.context.code_snippet == "x = 1 + 2"
    assert result.provenance.code_provided is True


def test_build_context_with_execution_output():
    """Execution output should be included in context."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="Why did this fail?",
        feature_id="PRG-40",
        code_snippet="x = 1 / 0",
        execution_output="ZeroDivisionError: division by zero",
    )
    assert result.is_valid
    assert result.context.execution_output == "ZeroDivisionError: division by zero"
    assert result.provenance.execution_output_provided is True


def test_build_context_provenance_missing_fields():
    """Requested but unresolved fields should appear in missing_fields."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="Question",
        feature_id="PRG-01",
        track_key="nonexistent-track",
        course_id=99999,
    )
    assert not result.is_valid
    assert "track" in result.provenance.missing_fields
    assert "course" in result.provenance.missing_fields


def test_completeness_score():
    """Completeness score should be 0.0-1.0."""
    builder = _make_builder(FakeSession({}), FakeUser())
    result = builder.build_context(
        question="Question",
        feature_id="PRG-01",
    )
    assert 0.0 <= result.provenance.completeness_score <= 1.0


# ---------------------------------------------------------------------------
# build_programming_ai_context tests
# ---------------------------------------------------------------------------


def test_build_programming_ai_context_function():
    """The standalone function should return a ProgrammingAIContext."""
    ctx = build_programming_ai_context(
        question="What is Python?",
        feature_id="PRG-01",
        mode="explain",
        student_level="beginner",
    )
    assert isinstance(ctx, ProgrammingAIContext)
    assert ctx.question == "What is Python?"
    assert ctx.feature_id == "PRG-01"
    assert ctx.mode == "explain"
    assert ctx.student_level == "beginner"


# ---------------------------------------------------------------------------
# context_to_pydantic tests
# ---------------------------------------------------------------------------


def test_context_to_pydantic():
    """The dataclass should convert to the Pydantic contract."""
    ctx = ProgrammingAIContext(
        domain_key="programming",
        track_key="computer-science-fundamentals",
        course_id=42,
        question="Test question",
        feature_id="PRG-01",
        mode="explain",
    )
    pydantic = context_to_pydantic(ctx)
    assert pydantic.domain_key == "programming"
    assert pydantic.track_key == "computer-science-fundamentals"
    assert pydantic.course_id == 42
    assert pydantic.question == "Test question"
    assert pydantic.feature_id == "PRG-01"


# ---------------------------------------------------------------------------
# Feature-to-profile mapping tests
# ---------------------------------------------------------------------------


def test_get_profile_for_feature():
    """Feature ID should map to the correct profile."""
    profile = get_profile_for_feature("PRG-01")
    assert profile is not None
    assert profile.name == "Concept Explanation"


def test_get_profile_for_unknown_feature():
    """Unknown feature ID should return default profile."""
    profile = get_profile_for_feature("PRG-99")
    assert profile is not None
    assert profile.name == "Technical Q&A"


# ---------------------------------------------------------------------------
# ContextProvenance tests
# ---------------------------------------------------------------------------


def test_context_provenance_defaults():
    """Default provenance should have all fields False."""
    p = ContextProvenance()
    assert p.domain_resolved is False
    assert p.track_resolved is False
    assert p.course_resolved is False
    assert p.lesson_resolved is False
    assert p.topic_resolved is False
    assert p.student_level_resolved is False
    assert p.code_provided is False
    assert p.execution_output_provided is False
    assert p.missing_fields == []


def test_completeness_score_all_resolved():
    """All fields resolved should give score 1.0."""
    p = ContextProvenance(
        domain_resolved=True,
        track_resolved=True,
        course_resolved=True,
        lesson_resolved=True,
        topic_resolved=True,
        student_level_resolved=True,
        code_provided=True,
        execution_output_provided=True,
    )
    assert p.completeness_score == 1.0


def test_completeness_score_none_resolved():
    """No fields resolved should give score 0.0."""
    p = ContextProvenance()
    assert p.completeness_score == 0.0


# ---------------------------------------------------------------------------
# ContextResolutionResult tests
# ---------------------------------------------------------------------------


def test_resolution_result_valid():
    """A result with context and no errors should be valid."""
    ctx = ProgrammingAIContext(
        question="Test",
        feature_id="PRG-01",
    )
    p = ContextProvenance(domain_resolved=True)
    pydantic_ctx = context_to_pydantic(ctx)
    result = ContextResolutionResult(context=pydantic_ctx, provenance=p)
    assert result.is_valid


def test_resolution_result_invalid_errors():
    """A result with errors should be invalid."""
    ctx = ProgrammingAIContext(
        question="   ",  # whitespace-only, will fail Pydantic min_length=1 after strip
        feature_id="PRG-01",
    )
    p = ContextProvenance()
    pydantic_ctx = context_to_pydantic(ctx)
    result = ContextResolutionResult(context=pydantic_ctx, provenance=p, errors=["Question empty"])
    assert not result.is_valid


def test_resolution_result_invalid_empty_question():
    """A result with empty question should be invalid even without errors."""
    ctx = ProgrammingAIContext(
        question="   ",  # whitespace-only
        feature_id="PRG-01",
    )
    p = ContextProvenance()
    pydantic_ctx = context_to_pydantic(ctx)
    result = ContextResolutionResult(context=pydantic_ctx, provenance=p)
    assert not result.is_valid
