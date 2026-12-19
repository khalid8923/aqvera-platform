"""Tests for Programming AI context composition."""

from ai.agents.programming.context_builder import ProgrammingAIContext
from ai.agents.programming.context_composition import (
    ComposedContext,
    compose_context,
    context_block_to_messages,
)
from ai.agents.programming.profiles import (
    CONCEPT_EXPLANATION,
    CODE_EXPLANATION,
    GUIDED_LEARNING,
)


def test_compose_context_basic():
    """Basic composition should include question and level."""
    context = ProgrammingAIContext(
        question="What is a variable?",
        feature_id="PRG-01",
        student_level="beginner",
    )
    result = compose_context(context, CONCEPT_EXPLANATION)
    assert isinstance(result, ComposedContext)
    assert "What is a variable?" in result.context_block
    assert "beginner" in result.context_block
    assert result.within_budget


def test_compose_context_with_track_and_topic():
    """Academic context should be included when available."""
    context = ProgrammingAIContext(
        question="How do loops work?",
        feature_id="PRG-01",
        student_level="intermediate",
        track_key="computer-science-fundamentals",
        topic="for loops",
    )
    result = compose_context(context, CONCEPT_EXPLANATION)
    assert "computer-science-fundamentals" in result.context_block
    assert "for loops" in result.context_block


def test_compose_context_with_code():
    """Code should be included when provided."""
    context = ProgrammingAIContext(
        question="Explain this",
        feature_id="PRG-01",
        student_level="beginner",
        code_snippet="x = 1 + 2",
    )
    result = compose_context(context, CODE_EXPLANATION)
    assert "x = 1 + 2" in result.context_block


def test_compose_context_truncates_code():
    """Code exceeding budget should be truncated with omission recorded."""
    long_code = "x = 1\n" * 5000  # ~7000 chars
    context = ProgrammingAIContext(
        question="Explain",
        feature_id="PRG-01",
        student_level="beginner",
        code_snippet=long_code,
    )
    result = compose_context(context, CODE_EXPLANATION)
    assert result.omitted_code_chars > 0


def test_compose_context_with_execution_output():
    """Execution output should be included when provided."""
    context = ProgrammingAIContext(
        question="Why did this fail?",
        feature_id="PRG-40",
        student_level="beginner",
        code_snippet="x = 1 / 0",
        execution_output="ZeroDivisionError",
    )
    result = compose_context(context, CODE_EXPLANATION)
    assert "ZeroDivisionError" in result.context_block


def test_compose_context_respects_budget():
    """Context exceeding budget should be trimmed."""
    context = ProgrammingAIContext(
        question="Q",
        feature_id="PRG-01",
        student_level="beginner",
        code_snippet="x = 1\n" * 10000,  # Very long code
    )
    result = compose_context(context, CODE_EXPLANATION, char_budget=500)
    # Should still contain the question
    assert "Q" in result.context_block


def test_compose_context_omits_not_applicable_fields():
    """Fields marked not_applicable should not appear."""
    context = ProgrammingAIContext(
        question="Explain concept",
        feature_id="PRG-01",
        student_level="beginner",
        code_snippet="x = 1",
        course_id=42,
    )
    result = compose_context(context, CONCEPT_EXPLANATION)
    # CONCEPT_EXPLANATION has course_id and lesson_id in not_applicable
    assert "Course ID:" not in result.context_block
    # code_snippet IS included (not in not_applicable anymore)
    assert "x = 1" in result.context_block


def test_context_block_to_messages():
    """Message conversion should produce system + user messages."""
    messages = context_block_to_messages(
        "Student question: What is Python?",
        "You are a tutor.",
    )
    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == "You are a tutor."
    assert messages[1]["role"] == "user"
    assert messages[1]["content"] == "Student question: What is Python?"


def test_compose_context_with_learning_objective():
    """Learning objective should be included when provided."""
    context = ProgrammingAIContext(
        question="Help me learn",
        feature_id="PRG-41",
        student_level="beginner",
        learning_objective="Understand variable scope",
        topic="variables",
    )
    result = compose_context(context, GUIDED_LEARNING)
    assert "Understand variable scope" in result.context_block
    assert "variables" in result.context_block
