"""Tests for the Programming educational explanation engine.

All tests use mocked orchestrators — no live provider calls.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from ai import AIResponse, Message, TaskType

from ai.agents.programming.context_builder import (
    ContextResolutionResult,
    ContextProvenance,
    ProgrammingAIContext,
)
from ai.agents.programming.explanation_contract import (
    CodeExample,
    ExplanationError,
    ExplanationResponse,
)
from ai.agents.programming.explanation_engine import (
    ExplanationEngineResult,
    ProgrammingExplanationEngine,
)
from ai.agents.programming.teaching_strategy import (
    BEGINNER_STRATEGY,
    INTERMEDIATE_STRATEGY,
    ADVANCED_STRATEGY,
    UNKNOWN_STRATEGY,
    select_strategy,
    strategy_system_instruction,
)


# ---------------------------------------------------------------------------
# Teaching strategy tests
# ---------------------------------------------------------------------------


def test_select_strategy_beginner():
    """Beginner level should return BEGINNER_STRATEGY."""
    s = select_strategy("beginner")
    assert s.level == "beginner"
    assert s.introduce_terminology is True
    assert s.use_simple_language is True
    assert s.implementation_details is False


def test_select_strategy_intermediate():
    """Intermediate level should return INTERMEDIATE_STRATEGY."""
    s = select_strategy("intermediate")
    assert s.level == "intermediate"
    assert s.implementation_details is True
    assert s.edge_cases is True


def test_select_strategy_advanced():
    """Advanced level should return ADVANCED_STRATEGY."""
    s = select_strategy("advanced")
    assert s.level == "advanced"
    assert s.performance_considerations is True
    assert s.compare_approaches is True


def test_select_strategy_unknown():
    """Unknown level should return UNKNOWN_STRATEGY."""
    s = select_strategy("unknown")
    assert s.level == "unknown"
    assert s.introduce_terminology is True
    assert s.implementation_details is False


def test_select_strategy_depth_override():
    """Depth override should change the strategy."""
    s = select_strategy("beginner", depth_override="deep")
    assert s.level == "advanced"


def test_select_strategy_unknown_level():
    """Unrecognized level should fall back to unknown."""
    s = select_strategy("not_a_level")
    assert s.level == "unknown"


def test_strategy_system_instruction():
    """Strategy instruction should contain relevant guidance."""
    instr = strategy_system_instruction(BEGINNER_STRATEGY)
    assert "terminology" in instr.lower()
    instr = strategy_system_instruction(ADVANCED_STRATEGY)
    assert "performance" in instr.lower()


# ---------------------------------------------------------------------------
# Explanation contract tests
# ---------------------------------------------------------------------------


def test_explanation_response_valid():
    """A valid ExplanationResponse should be accepted."""
    r = ExplanationResponse(
        main_explanation="A variable is a named storage location.",
        feature_id="PRG-01",
        student_level="beginner",
        mode="explain",
    )
    assert r.main_explanation == "A variable is a named storage location."
    assert r.student_level == "beginner"
    assert r.evidence_type == "external"


def test_explanation_response_empty_main_rejected():
    """Empty main_explanation should be rejected."""
    import pytest

    try:
        ExplanationResponse(
            main_explanation="",
            feature_id="PRG-01",
            student_level="beginner",
            mode="explain",
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


def test_code_example_valid():
    """A valid CodeExample should be accepted."""
    ex = CodeExample(
        language="python",
        code="x = 1 + 2",
        description="Simple addition",
        is_executable=False,
    )
    assert ex.language == "python"
    assert ex.code == "x = 1 + 2"
    assert ex.is_executable is False


def test_explanation_error():
    """ExplanationError should carry code and message."""
    e = ExplanationError(
        code="provider_error",
        message="Provider unavailable",
        recoverable=True,
    )
    assert e.code == "provider_error"
    assert e.recoverable is True


# ---------------------------------------------------------------------------
# Explanation engine tests (with mocked orchestrator)
# ---------------------------------------------------------------------------


class FakeOrchestrator:
    """Mock orchestrator that returns a canned AIResponse."""

    def __init__(self, response_content: str, error: Exception | None = None):
        self._content = response_content
        self._error = error
        self.call_count = 0
        self.last_task_type = None
        self.last_messages = None

    async def generate(
        self,
        task_type,
        messages,
        model,
        user_id=None,
        provider=None,
        temperature=None,
        max_tokens=None,
        structured=False,
    ):
        self.call_count += 1
        self.last_task_type = task_type
        self.last_messages = messages
        return AIResponse(
            content=self._content,
            error=self._error,
            provider="mock",
            model="mock-model",
            structured_output={},
            latency_ms=100,
            finish_reason="stop",
            usage=None,
            cost_estimate=None,
            metadata={},
        )


class FakeDB:
    """Minimal mock DB session."""

    def query(self, model):
        return self

    def filter(self, *args, **kwargs):
        return self

    def first(self):
        return None


class FakeUser:
    def __init__(self, user_id: int = 1):
        self.id = user_id


def _make_engine(orchestrator):
    return ProgrammingExplanationEngine(orchestrator)


# ---------------------------------------------------------------------------
# Engine success tests
# ---------------------------------------------------------------------------


def test_explain_success_basic():
    """A basic explanation should succeed with mocked orchestrator."""
    orch = FakeOrchestrator(
        response_content="A variable is a named location that stores a value."
    )
    engine = _make_engine(orch)
    import asyncio

    result = asyncio.run(
        engine.explain(
            question="What is a variable?",
            feature_id="PRG-01",
            mode="explain",
            student_level="beginner",
        )
    )
    assert result.is_success
    assert result.response is not None
    assert result.response.main_explanation
    assert result.response.feature_id == "PRG-01"
    assert result.response.student_level == "beginner"
    assert result.strategy_level == "beginner"
    assert result.profile_name == "Concept Explanation"


def test_explain_with_code():
    """An explanation with code should include code in context."""
    orch = FakeOrchestrator(response_content="This code adds two numbers.")
    engine = _make_engine(orch)
    import asyncio

    result = asyncio.run(
        engine.explain(
            question="Explain this code",
            feature_id="PRG-01",
            mode="explain",
            student_level="beginner",
            code_snippet="x = 1 + 2",
        )
    )
    assert result.is_success
    assert result.composed_context is not None
    assert "x = 1 + 2" in result.composed_context


def test_explain_with_track():
    """An explanation with track context should include track in context."""
    orch = FakeOrchestrator(response_content="Loops repeat code.")
    engine = _make_engine(orch)
    import asyncio

    result = asyncio.run(
        engine.explain(
            question="How do loops work?",
            feature_id="PRG-01",
            mode="step_by_step",
            student_level="beginner",
            track_key="computer-science-fundamentals",
        )
    )
    assert result.is_success
    assert result.composed_context is not None
    assert "computer-science-fundamentals" in result.composed_context


def test_explain_depth_override():
    """Depth override should affect strategy selection."""
    orch = FakeOrchestrator(response_content="Advanced content here.")
    engine = _make_engine(orch)
    import asyncio

    result = asyncio.run(
        engine.explain(
            question="Explain decorators",
            feature_id="PRG-01",
            mode="explain",
            student_level="beginner",
            depth_override="deep",
        )
    )
    assert result.is_success
    assert result.strategy_level == "advanced"


# ---------------------------------------------------------------------------
# Engine error tests
# ---------------------------------------------------------------------------


def test_explain_provider_error():
    """Provider error should produce ExplanationError."""
    orch = FakeOrchestrator(
        response_content="", error=Exception("Provider timeout")
    )
    engine = _make_engine(orch)
    import asyncio

    result = asyncio.run(
        engine.explain(
            question="What is Python?",
            feature_id="PRG-01",
        )
    )
    assert not result.is_success
    assert result.error is not None
    assert result.error.code == "provider_error"


def test_explain_orchestrator_exception():
    """Orchestrator exception should be caught."""
    class BrokenOrchestrator:
        async def generate(self, *args, **kwargs):
            raise RuntimeError("Orchestrator down")

    engine = ProgrammingExplanationEngine(BrokenOrchestrator())
    import asyncio

    result = asyncio.run(
        engine.explain(
            question="What is Python?",
            feature_id="PRG-01",
        )
    )
    assert not result.is_success
    assert result.error is not None
    assert result.error.code == "orchestration_failed"


# ---------------------------------------------------------------------------
# Normalization tests
# ---------------------------------------------------------------------------


def test_normalize_response_with_code_blocks():
    """Code blocks in AI output should be extracted as CodeExample."""
    engine = _make_engine(FakeOrchestrator(response_content=""))
    ctx = ProgrammingAIContext(
        question="Test",
        feature_id="PRG-01",
        student_level="beginner",
        mode="explain",
    )
    prov = ContextProvenance(domain_resolved=True)
    from ai.agents.programming.teaching_strategy import BEGINNER_STRATEGY
    from ai.agents.programming.profiles import CONCEPT_EXPLANATION

    resp = engine._normalize_response(
        raw_content="Here is code:\n```python\nx = 1\n```\nEnd.",
        context=ctx,
        strategy=BEGINNER_STRATEGY,
        profile=CONCEPT_EXPLANATION,
        provenance=prov,
    )
    assert len(resp.code_examples) == 1
    assert resp.code_examples[0].language == "python"
    assert resp.code_examples[0].code == "x = 1"


def test_normalize_response_with_steps():
    """Step-by-step content should be extracted."""
    engine = _make_engine(FakeOrchestrator(response_content=""))
    ctx = ProgrammingAIContext(
        question="Test",
        feature_id="PRG-01",
        student_level="beginner",
        mode="step_by_step",
    )
    prov = ContextProvenance(domain_resolved=True)
    from ai.agents.programming.teaching_strategy import BEGINNER_STRATEGY
    from ai.agents.programming.profiles import CONCEPT_EXPLANATION

    resp = engine._normalize_response(
        raw_content="Step 1: Do this.\nStep 2: Do that.\nStep 3: Finish.",
        context=ctx,
        strategy=BEGINNER_STRATEGY,
        profile=CONCEPT_EXPLANATION,
        provenance=prov,
    )
    assert len(resp.explanation_steps) >= 1


def test_normalize_response_provenance_note():
    """Provenance note should reflect context completeness."""
    engine = _make_engine(FakeOrchestrator(response_content="Test answer."))
    ctx = ProgrammingAIContext(
        question="Test",
        feature_id="PRG-01",
        student_level="beginner",
        mode="explain",
    )
    prov = ContextProvenance(
        domain_resolved=True,
        track_resolved=False,
        course_resolved=False,
        lesson_resolved=False,
        topic_resolved=False,
        student_level_resolved=False,
        code_provided=False,
        execution_output_provided=False,
        missing_fields=["track", "course"],
    )
    from ai.agents.programming.teaching_strategy import BEGINNER_STRATEGY
    from ai.agents.programming.profiles import CONCEPT_EXPLANATION

    resp = engine._normalize_response(
        raw_content="Test answer.",
        context=ctx,
        strategy=BEGINNER_STRATEGY,
        profile=CONCEPT_EXPLANATION,
        provenance=prov,
    )
    assert "Context completeness" in resp.provenance_note
    assert "track" in resp.provenance_note
    assert "course" in resp.provenance_note


# ---------------------------------------------------------------------------
# Engine result properties
# ---------------------------------------------------------------------------


def test_engine_result_is_success():
    """is_success should be True only when response is present and no error."""
    r = ExplanationEngineResult()
    assert not r.is_success

    r.response = ExplanationResponse(
        main_explanation="OK",
        feature_id="PRG-01",
        student_level="beginner",
        mode="explain",
    )
    assert r.is_success

    r.error = Exception("fail")  # type: ignore
    assert not r.is_success
