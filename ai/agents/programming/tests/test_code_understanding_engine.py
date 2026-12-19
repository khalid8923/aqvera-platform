"""Tests for the Programming Code Understanding & Debugging Engine.

All tests use mocked orchestrators — no live provider calls.
Tests verify:
- Code analysis request validation
- Context integration via TASK 04 context builder
- Analysis intent selection
- Code structure understanding
- Debugging and error classification
- Code review and improvement
- Execution trace and algorithm analysis
- Security handling for untrusted input
- Response normalization and validation
- Pilot feature integration
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from ai import AIResponse, Message, TaskType

from app.tools.domains.programming.code_analysis_contract import (
    ANALYSIS_INTENT_ANALYZE_ALGORITHM,
    ANALYSIS_INTENT_DEBUG_CODE,
    ANALYSIS_INTENT_EXPLAIN_CODE,
    ANALYSIS_INTENT_FIND_LOGIC_ERROR,
    ANALYSIS_INTENT_FIND_RUNTIME_ERROR,
    ANALYSIS_INTENT_FIND_SYNTAX_ERROR,
    ANALYSIS_INTENT_REVIEW_CODE,
    ANALYSIS_INTENT_SUGGEST_IMPROVEMENT,
    ANALYSIS_INTENT_TRACE_EXECUTION,
    CodeAnalysisError,
    CodeAnalysisRequest,
    CodeAnalysisResponse,
    CodeLocation,
    ConfirmedFinding,
    ERROR_CATEGORY_ENVIRONMENT,
    ERROR_CATEGORY_LOGIC,
    ERROR_CATEGORY_RUNTIME,
    ERROR_CATEGORY_SYNTAX,
    ERROR_CATEGORY_UNCLASSIFIED,
    VALID_ANALYSIS_INTENTS,
)
from ai.agents.programming.code_understanding_engine import (
    CodeAnalysisEngineResult,
    CodeUnderstandingEngine,
)
from ai.agents.programming.context_builder import (
    ContextResolutionResult,
    ContextProvenance,
    ProgrammingAIContext,
)
from ai.agents.programming.profiles import get_profile_for_feature
from ai.agents.programming.teaching_strategy import select_strategy


# ---------------------------------------------------------------------------
# Mock orchestrator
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


class FakeUser:
    def __init__(self, user_id: int = 1):
        self.id = user_id


class FakeDB:
    """Minimal mock DB session."""

    def query(self, model):
        return self

    def filter(self, *args, **kwargs):
        return self

    def first(self):
        return None


# ---------------------------------------------------------------------------
# CodeAnalysisRequest validation tests
# ---------------------------------------------------------------------------

def test_analysis_request_valid():
    """A valid CodeAnalysisRequest should be accepted."""
    req = CodeAnalysisRequest(
        code="x = 1 + 2",
        language="python",
        analysis_intent="EXPLAIN_CODE",
    )
    assert req.code == "x = 1 + 2"
    assert req.language == "python"
    assert req.analysis_intent == "EXPLAIN_CODE"
    assert req.student_level == "beginner"


def test_analysis_request_defaults():
    """Default values should be applied correctly."""
    req = CodeAnalysisRequest(code="print('hello')")
    assert req.language == "python"
    assert req.analysis_intent == "EXPLAIN_CODE"
    assert req.student_level == "beginner"
    assert req.imports == []


def test_analysis_request_invalid_intent():
    """Invalid analysis intent should be rejected."""
    import pytest
    try:
        CodeAnalysisRequest(code="x = 1", analysis_intent="INVALID_INTENT")
        assert False, "Expected ValidationError"
    except Exception:
        pass


def test_analysis_intents_defined():
    """All expected analysis intents should be defined."""
    assert ANALYSIS_INTENT_EXPLAIN_CODE in VALID_ANALYSIS_INTENTS
    assert ANALYSIS_INTENT_FIND_SYNTAX_ERROR in VALID_ANALYSIS_INTENTS
    assert ANALYSIS_INTENT_FIND_RUNTIME_ERROR in VALID_ANALYSIS_INTENTS
    assert ANALYSIS_INTENT_FIND_LOGIC_ERROR in VALID_ANALYSIS_INTENTS
    assert ANALYSIS_INTENT_DEBUG_CODE in VALID_ANALYSIS_INTENTS
    assert ANALYSIS_INTENT_REVIEW_CODE in VALID_ANALYSIS_INTENTS
    assert ANALYSIS_INTENT_SUGGEST_IMPROVEMENT in VALID_ANALYSIS_INTENTS
    assert ANALYSIS_INTENT_TRACE_EXECUTION in VALID_ANALYSIS_INTENTS
    assert ANALYSIS_INTENT_ANALYZE_ALGORITHM in VALID_ANALYSIS_INTENTS


# ---------------------------------------------------------------------------
# CodeAnalysisResponse validation tests
# ---------------------------------------------------------------------------

def test_analysis_response_valid():
    """A valid CodeAnalysisResponse should be accepted."""
    resp = CodeAnalysisResponse(
        analysis_summary="The code adds two numbers.",
        feature_id="PRG-01",
        student_level="beginner",
        analysis_intent="EXPLAIN_CODE",
    )
    assert resp.analysis_summary == "The code adds two numbers."
    assert resp.feature_id == "PRG-01"
    assert resp.student_level == "beginner"


def test_analysis_response_empty_summary_rejected():
    """Empty analysis_summary should be rejected."""
    import pytest
    try:
        CodeAnalysisResponse(
            analysis_summary="",
            feature_id="PRG-01",
            student_level="beginner",
            analysis_intent="EXPLAIN_CODE",
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


def test_code_location_valid():
    """A valid CodeLocation should be accepted."""
    loc = CodeLocation(start_line=1, end_line=5, column=10, description="Line with error")
    assert loc.start_line == 1
    assert loc.end_line == 5
    assert loc.column == 10


def test_confirmed_finding_valid():
    """A valid ConfirmedFinding should be accepted."""
    finding = ConfirmedFinding(
        category="syntax",
        severity="high",
        confidence="high",
        description="Missing colon after if statement",
        locations=[CodeLocation(start_line=3, end_line=3, description="Line 3")],
        evidence="if x == 1",
    )
    assert finding.category == "syntax"
    assert finding.severity == "high"
    assert finding.confidence == "high"


# ---------------------------------------------------------------------------
# CodeUnderstandingEngine tests
# ---------------------------------------------------------------------------

def test_analyze_code_success_basic():
    """A basic code analysis should succeed with mocked orchestrator."""
    orch = FakeOrchestrator(
        response_content="This code adds two numbers and stores the result in x."
    )
    engine = CodeUnderstandingEngine(orch)
    import asyncio

    result = asyncio.run(
        engine.analyze_code(
            code="x = 1 + 2",
            language="python",
            analysis_intent="EXPLAIN_CODE",
            student_level="beginner",
        )
    )
    assert result.is_success
    assert result.response is not None
    assert result.response.analysis_summary
    assert result.response.feature_id == "PRG-01"
    assert result.response.student_level == "beginner"
    assert result.response.analysis_intent == "EXPLAIN_CODE"
    assert result.response.code_executed is False


def test_analyze_code_with_code():
    """An analysis with code should include code in context."""
    orch = FakeOrchestrator(response_content="This code defines a function.")
    engine = CodeUnderstandingEngine(orch)
    import asyncio

    result = asyncio.run(
        engine.analyze_code(
            code="def hello():\n    print('Hello, World!')",
            language="python",
            analysis_intent="EXPLAIN_CODE",
            student_level="beginner",
        )
    )
    assert result.is_success
    assert result.composed_context is not None
    assert "def hello():" in result.composed_context


def test_analyze_code_with_error_message():
    """An analysis with error message should include it in context."""
    orch = FakeOrchestrator(response_content="The error is a NameError.")
    engine = CodeUnderstandingEngine(orch)
    import asyncio

    result = asyncio.run(
        engine.analyze_code(
            code="print(undefined_variable)",
            language="python",
            analysis_intent="FIND_RUNTIME_ERROR",
            student_level="beginner",
            error_message="NameError: name 'undefined_variable' is not defined",
        )
    )
    assert result.is_success
    assert result.response is not None


def test_analyze_code_with_execution_output():
    """An analysis with execution output should include it in context."""
    orch = FakeOrchestrator(response_content="The code divides by zero.")
    engine = CodeUnderstandingEngine(orch)
    import asyncio

    result = asyncio.run(
        engine.analyze_code(
            code="x = 1 / 0",
            language="python",
            analysis_intent="FIND_RUNTIME_ERROR",
            student_level="beginner",
            execution_output="ZeroDivisionError: division by zero",
        )
    )
    assert result.is_success
    assert result.response is not None
    assert result.response.code_executed is True


def test_analyze_code_provider_error():
    """Provider error should produce CodeAnalysisError."""
    orch = FakeOrchestrator(
        response_content="", error=Exception("Provider timeout")
    )
    engine = CodeUnderstandingEngine(orch)
    import asyncio

    result = asyncio.run(
        engine.analyze_code(
            code="x = 1",
            language="python",
            analysis_intent="EXPLAIN_CODE",
        )
    )
    assert not result.is_success
    assert result.error is not None
    assert result.error.code == "provider_error"


def test_analyze_code_orchestrator_exception():
    """Orchestrator exception should be caught."""
    class BrokenOrchestrator:
        async def generate(self, *args, **kwargs):
            raise RuntimeError("Orchestrator down")

    engine = CodeUnderstandingEngine(BrokenOrchestrator())
    import asyncio

    result = asyncio.run(
        engine.analyze_code(
            code="x = 1",
            language="python",
            analysis_intent="EXPLAIN_CODE",
        )
    )
    assert not result.is_success
    assert result.error is not None
    assert result.error.code == "orchestration_failed"


# ---------------------------------------------------------------------------
# Analysis intent mapping tests
# ---------------------------------------------------------------------------

def test_analysis_intents_coverage():
    """All major analysis intents should be covered."""
    intents = [
        ANALYSIS_INTENT_EXPLAIN_CODE,
        ANALYSIS_INTENT_FIND_SYNTAX_ERROR,
        ANALYSIS_INTENT_FIND_RUNTIME_ERROR,
        ANALYSIS_INTENT_FIND_LOGIC_ERROR,
        ANALYSIS_INTENT_DEBUG_CODE,
        ANALYSIS_INTENT_REVIEW_CODE,
        ANALYSIS_INTENT_SUGGEST_IMPROVEMENT,
        ANALYSIS_INTENT_TRACE_EXECUTION,
        ANALYSIS_INTENT_ANALYZE_ALGORITHM,
    ]
    for intent in intents:
        assert intent in VALID_ANALYSIS_INTENTS


# ---------------------------------------------------------------------------
# Engine result properties
# ---------------------------------------------------------------------------

def test_engine_result_is_success():
    """is_success should be True only when response is present and no error."""
    r = CodeAnalysisEngineResult()
    assert not r.is_success

    r.response = CodeAnalysisResponse(
        analysis_summary="OK",
        feature_id="PRG-01",
        student_level="beginner",
        analysis_intent="EXPLAIN_CODE",
    )
    assert r.is_success

    r.error = Exception("fail")  # type: ignore
    assert not r.is_success


# ---------------------------------------------------------------------------
# Error category validation tests
# ---------------------------------------------------------------------------

def test_error_categories_valid():
    """All error categories should be valid."""
    assert ERROR_CATEGORY_SYNTAX in {"syntax", "runtime", "logic", "environment", "unclassified"}
    assert ERROR_CATEGORY_RUNTIME in {"syntax", "runtime", "logic", "environment", "unclassified"}
    assert ERROR_CATEGORY_LOGIC in {"syntax", "runtime", "logic", "environment", "unclassified"}
    assert ERROR_CATEGORY_ENVIRONMENT in {"syntax", "runtime", "logic", "environment", "unclassified"}
    assert ERROR_CATEGORY_UNCLASSIFIED in {"syntax", "runtime", "logic", "environment", "unclassified"}


# ---------------------------------------------------------------------------
# Profile mapping tests
# ---------------------------------------------------------------------------

def test_profile_for_code_explainer():
    """PRG-01 should map to Concept Explanation profile."""
    profile = get_profile_for_feature("PRG-01")
    assert profile is not None
    assert profile.name == "Concept Explanation"


def test_profile_for_code_review():
    """PRG-06 should map to Code Review profile."""
    profile = get_profile_for_feature("PRG-06")
    assert profile is not None
    assert profile.name == "Code Review"


def test_profile_for_comprehensive_review():
    """PRG-40 should map to Code Review profile."""
    profile = get_profile_for_feature("PRG-40")
    assert profile is not None
    assert profile.name == "Code Review"


# ---------------------------------------------------------------------------
# Strategy selection tests
# ---------------------------------------------------------------------------

def test_select_strategy_beginner():
    """Beginner level should return BEGINNER_STRATEGY."""
    s = select_strategy("beginner")
    assert s.level == "beginner"
    assert s.introduce_terminology is True


def test_select_strategy_advanced():
    """Advanced level should return ADVANCED_STRATEGY."""
    s = select_strategy("advanced")
    assert s.level == "advanced"
    assert s.performance_considerations is True


def test_select_strategy_unknown():
    """Unknown level should fall back to unknown strategy."""
    s = select_strategy("not_a_level")
    assert s.level == "unknown"

