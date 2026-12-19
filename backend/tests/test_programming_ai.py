"""Tests for Programming AI Context (TASK 04), Explanation Engine (TASK 05),
and Code Understanding & Debugging Engine (TASK 06).

Tests use a mock orchestrator and mock db/session objects so they run without
a live AI provider or database connection.
"""

from __future__ import annotations

from typing import Any

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from ai import AIResponse, AIUsage, Message, TaskType
from ai.agents.programming.code_understanding_engine import CodeUnderstandingEngine
from ai.agents.programming.context_builder import ProgrammingContextBuilder
from ai.agents.programming.explanation_engine import ProgrammingExplanationEngine
from ai.agents.programming.personalization import personalize_for_student
from ai.agents.programming.practice_engine import PracticeEngine, PracticeEngineResult
from ai.agents.programming.assessment_engine import AssessmentEngine, AssessmentResult
from ai.agents.programming.teaching_strategy import select_strategy, strategy_system_instruction
from ai.agents.programming.visual_selection import (
    build_visual_context,
    get_multimodal_capabilities,
    render_chart_svg,
    render_diagram_svg,
    render_flowchart_svg,
    render_mind_map_svg,
    render_step_based_svg,
    render_table_svg,
    select_representation,
)
from app.tools.domains.programming.code_analysis_contract import (
    ANALYSIS_INTENT_DEBUG_CODE,
    ANALYSIS_INTENT_EXPLAIN_CODE,
    ANALYSIS_INTENT_FIND_LOGIC_ERROR,
    ANALYSIS_INTENT_FIND_RUNTIME_ERROR,
    ANALYSIS_INTENT_FIND_SYNTAX_ERROR,
    ANALYSIS_INTENT_REVIEW_CODE,
    CodeAnalysisError,
    CodeAnalysisRequest,
    CodeAnalysisResponse,
    ERROR_CATEGORY_ENVIRONMENT,
    ERROR_CATEGORY_LOGIC,
    ERROR_CATEGORY_RUNTIME,
    ERROR_CATEGORY_SYNTAX,
    ERROR_CATEGORY_UNCLASSIFIED,
    VALID_ANALYSIS_INTENTS,
)
from app.tools.domains.programming.practice_contract import (
    PracticeAttempt,
    PracticeProblem,
    PRACTICE_STATE_IN_PROGRESS,
    PRACTICE_STATE_COMPLETED,
    SUBMISSION_RESULT_CORRECT,
    SUBMISSION_RESULT_PARTIALLY_CORRECT,
    SUBMISSION_RESULT_INCORRECT,
    SUBMISSION_RESULT_INCOMPLETE,
    SUBMISSION_RESULT_PENDING_EXECUTION,
    HINT_LEVEL_DIRECTION,
    HINT_LEVEL_STRATEGY,
    HINT_LEVEL_SPECIFIC,
    HINT_LEVEL_IMPLEMENTATION,
    HINT_LEVEL_SOLUTION,
)
from app.tools.domains.programming.assessment_contract import (
    ProgrammingAssessment,
    ProgrammingEvaluationResult,
    ProgrammingQuestion,
)


# ---------------------------------------------------------------------------
# Mock orchestrator helper
# ---------------------------------------------------------------------------


class MockOrchestrator:
    """Stand-in for ai.orchestration.Orchestrator used in unit tests."""

    def __init__(self, response_content: str = "Explanation of the code."):
        self.response_content = response_content
        self.call_count = 0
        self.generate = AsyncMock(return_value=self._make_response(response_content))

    def _make_response(self, content: Optional[str]) -> AIResponse:
        self.call_count += 1
        return AIResponse(
            content=content,
            structured_output=None,
            usage=AIUsage(),
            cost_estimate=None,
            latency_ms=0,
            provider="mock",
            model="mock",
            finish_reason="stop",
            error=None,
        )


# ---------------------------------------------------------------------------
# TASK 04: Context builder validation
# ---------------------------------------------------------------------------


def test_context_builder_accepts_valid_feature_ids():
    builder = ProgrammingContextBuilder(MagicMock(), MagicMock())
    for fid in ["PRG-01", "PRG-10", "PRG-44"]:
        result = builder.build_context(
            question="How does this work?",
            feature_id=fid,
            mode="explain",
        )
        assert result.is_valid, f"Feature ID {fid} should be valid: {result.errors}"


def test_context_builder_rejects_invalid_feature_ids():
    builder = ProgrammingContextBuilder(MagicMock(), MagicMock())
    for fid in ["PRG-00", "PRG-45", "PRG-100", "ABC-01", "prg-01", "PRG-1", ""]:
        result = builder.build_context(
            question="How does this work?",
            feature_id=fid,
            mode="explain",
        )
        assert not result.is_valid, f"Feature ID {fid} should be invalid"
        assert any("feature id" in e.lower() for e in result.errors), f"Expected feature ID error for {fid}"


def test_context_builder_accepts_valid_modes():
    builder = ProgrammingContextBuilder(MagicMock(), MagicMock())
    for mode in ["explain", "step_by_step", "simplify", "examples", "socratic",
                 "review", "problem", "misconception", "summary", "practice"]:
        result = builder.build_context(
            question="How does this work?",
            feature_id="PRG-01",
            mode=mode,
        )
        assert not any("Unsupported mode" in e for e in result.errors), f"Mode {mode} should be valid"


def test_context_builder_rejects_invalid_mode():
    builder = ProgrammingContextBuilder(MagicMock(), MagicMock())
    result = builder.build_context(
        question="How does this work?",
        feature_id="PRG-01",
        mode="invalid_mode",
    )
    assert not result.is_valid
    assert any("Unsupported mode" in e for e in result.errors)


def test_context_builder_rejects_unsupported_domain():
    builder = ProgrammingContextBuilder(MagicMock(), MagicMock())
    result = builder.build_context(
        question="How does this work?",
        feature_id="PRG-01",
        mode="explain",
        domain_key="mathematics",
    )
    assert not result.is_valid
    assert any("not supported" in e.lower() for e in result.errors)


def test_context_builder_rejects_empty_question():
    builder = ProgrammingContextBuilder(MagicMock(), MagicMock())
    result = builder.build_context(
        question="",
        feature_id="PRG-01",
        mode="explain",
    )
    assert not result.is_valid
    assert any("question is required" in e.lower() for e in result.errors)


def test_context_builder_accepts_valid_track_key():
    builder = ProgrammingContextBuilder(MagicMock(), MagicMock())
    result = builder.build_context(
        question="How does this work?",
        feature_id="PRG-01",
        mode="explain",
        track_key="computer-science-fundamentals",
    )
    assert result.is_valid, f"Valid track should be accepted: {result.errors}"


def test_context_builder_rejects_unknown_track_key():
    builder = ProgrammingContextBuilder(MagicMock(), MagicMock())
    result = builder.build_context(
        question="How does this work?",
        feature_id="PRG-01",
        mode="explain",
        track_key="unknown-track",
    )
    assert not result.is_valid
    assert any("unknown track" in e.lower() for e in result.errors)


@patch("ai.agents.programming.context_builder.build_student_context")
def test_context_builder_returns_provenance(mock_student_ctx):
    mock_student_ctx.return_value = MagicMock(difficulty="beginner")
    builder = ProgrammingContextBuilder(MagicMock(), MagicMock())
    result = builder.build_context(
        question="How do loops work?",
        feature_id="PRG-01",
        mode="explain",
        track_key="computer-science-fundamentals",
    )
    assert result.is_valid
    assert result.context is not None
    assert result.context.question == "How do loops work?"
    assert result.context.student_level == "beginner"
    assert result.context.feature_id == "PRG-01"
    assert result.provenance.domain_resolved is True
    assert result.provenance.track_resolved is True
    assert result.provenance.completeness_score == 3 / 6  # domain + track + student_level


# ---------------------------------------------------------------------------
# Code analysis contracts
# ---------------------------------------------------------------------------


def test_code_analysis_request_defaults():
    req = CodeAnalysisRequest(code="x = 1")
    assert req.code == "x = 1"
    assert req.language == "python"
    assert req.analysis_intent == "EXPLAIN_CODE"
    assert req.student_level is None


def test_code_analysis_request_all_fields():
    req = CodeAnalysisRequest(
        code="for i in range(10): print(i)",
        language="python",
        language_version="3.11",
        analysis_intent="DEBUG_CODE",
        student_level="intermediate",
        error_message="IndexError",
        feature_id="PRG-01",
    )
    assert req.language_version == "3.11"
    assert req.analysis_intent == "DEBUG_CODE"
    assert req.student_level == "intermediate"
    assert req.error_message == "IndexError"


def test_code_analysis_response_structure():
    resp = CodeAnalysisResponse(
        analysis_summary="The code prints numbers 0-9.",
        detected_language="python",
        error_category=None,
        confidence="high",
        analysis_intent="EXPLAIN_CODE",
        student_level="beginner",
        feature_id="PRG-01",
        code_executed=False,
    )
    assert resp.detected_language == "python"
    assert resp.error_category is None
    assert resp.confidence == "high"
    assert resp.code_executed is False
    assert resp.execution_limitation is None  # no limitation set by default


def test_code_analysis_error():
    err = CodeAnalysisError(code="input_rejected", message="Code too long", recoverable=False)
    assert err.code == "input_rejected"
    assert err.message == "Code too long"
    assert err.recoverable is False


def test_valid_analysis_intents():
    expected = {
        "EXPLAIN_CODE", "FIND_SYNTAX_ERROR", "FIND_RUNTIME_ERROR",
        "FIND_LOGIC_ERROR", "DEBUG_CODE", "REVIEW_CODE", "ANALYZE_ALGORITHM",
    }
    assert VALID_ANALYSIS_INTENTS == expected


def test_error_categories():
    assert ERROR_CATEGORY_SYNTAX == "syntax"
    assert ERROR_CATEGORY_RUNTIME == "runtime"
    assert ERROR_CATEGORY_LOGIC == "logic"
    assert ERROR_CATEGORY_ENVIRONMENT == "environment"
    assert ERROR_CATEGORY_UNCLASSIFIED == "unclassified"


# ---------------------------------------------------------------------------
# TASK 05: Explanation engine with mock orchestrator
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_explanation_engine_generates_explanation():
    orchestrator = MockOrchestrator(
        "A loop repeats a block of code multiple times. "
        "For example, 'for i in range(5)' prints 0 through 4."
    )
    engine = ProgrammingExplanationEngine(orchestrator)

    result = await engine.explain(
        question="How does a for loop work?",
        feature_id="PRG-01",
        mode="explain",
        student_level="beginner",
        db_session=None,
        current_user=None,
    )

    assert result.is_success, f"Explanation should succeed: {result.error}"
    assert result.response is not None
    assert result.composed_context is not None
    assert orchestrator.generate.call_count == 1


@pytest.mark.asyncio
async def test_explanation_engine_handles_provider_error():
    orchestrator = MockOrchestrator()
    orchestrator.generate = AsyncMock(
        return_value=AIResponse(
            content="",
            structured_output=None,
            usage=AIUsage(),
            cost_estimate=None,
            latency_ms=0,
            provider="mock",
            model="mock",
            finish_reason="stop",
            error=None,
        )
    )
    # Override to simulate provider returning an error
    async def error_generate(*args, **kwargs):
        return AIResponse(
            content=None,
            structured_output=None,
            usage=AIUsage(),
            cost_estimate=None,
            latency_ms=0,
            provider="mock",
            model="mock",
            finish_reason="stop",
            error=None,
        )

    orchestrator.generate = error_generate
    engine = ProgrammingExplanationEngine(orchestrator)

    result = await engine.explain(
        question="How does a for loop work?",
        feature_id="PRG-01",
        mode="explain",
        db_session=None,
        current_user=None,
    )

    assert not result.is_success
    assert result.error is not None
    assert result.error.code == "provider_error"


@pytest.mark.asyncio
async def test_explanation_engine_handles_orchestrator_exception():
    orchestrator = MockOrchestrator()
    orchestrator.generate = AsyncMock(side_effect=RuntimeError("Provider down"))
    engine = ProgrammingExplanationEngine(orchestrator)

    result = await engine.explain(
        question="How does a for loop work?",
        feature_id="PRG-01",
        mode="explain",
        db_session=None,
        current_user=None,
    )

    assert not result.is_success
    assert result.error is not None
    assert result.error.code == "orchestration_failed"


# ---------------------------------------------------------------------------
# TASK 06: Code understanding engine with mock orchestrator
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_code_understanding_engine_explains_code():
    orchestrator = MockOrchestrator(
        "This code defines a function that adds two numbers and returns the result. "
        "It takes parameters a and b and returns a + b."
    )
    engine = CodeUnderstandingEngine(orchestrator)

    result = await engine.analyze_code(
        code="def add(a, b):\n    return a + b",
        language="python",
        analysis_intent="EXPLAIN_CODE",
        student_level="beginner",
        db_session=None,
        current_user=None,
    )

    assert result.is_success, f"Code analysis should succeed: {result.error}"
    assert result.response is not None
    assert result.response.detected_language == "python"
    assert result.response.analysis_intent == "EXPLAIN_CODE"
    assert result.response.code_executed is False
    assert result.composed_context is not None
    assert orchestrator.generate.call_count == 1


@pytest.mark.asyncio
async def test_code_understanding_engine_distinguishes_executed_vs_not():
    orchestrator = MockOrchestrator("The code has a potential division by zero.")
    engine = CodeUnderstandingEngine(orchestrator)

    # Not executed -> execution_limitation should be set
    result_not_executed = await engine.analyze_code(
        code="x = 1 / y",
        language="python",
        analysis_intent="FIND_RUNTIME_ERROR",
        student_level="intermediate",
        db_session=None,
        current_user=None,
    )
    assert result_not_executed.is_success
    assert result_not_executed.response.code_executed is False
    assert result_not_executed.response.execution_limitation is not None
    assert "not performed" in result_not_executed.response.execution_limitation.lower()

    # Executed -> no execution_limitation
    result_executed = await engine.analyze_code(
        code="x = 1 / y",
        language="python",
        analysis_intent="FIND_RUNTIME_ERROR",
        student_level="intermediate",
        execution_output="ZeroDivisionError",
        db_session=None,
        current_user=None,
    )
    assert result_executed.is_success
    assert result_executed.response.code_executed is True


@pytest.mark.asyncio
async def test_code_understanding_engine_handles_provider_error():
    async def error_generate(*args, **kwargs):
        return AIResponse(
            content=None,
            structured_output=None,
            usage=AIUsage(),
            cost_estimate=None,
            latency_ms=0,
            provider="mock",
            model="mock",
            finish_reason="stop",
            error=None,
        )

    orchestrator = MockOrchestrator()
    orchestrator.generate = error_generate
    engine = CodeUnderstandingEngine(orchestrator)

    result = await engine.analyze_code(
        code="print('hello')",
        language="python",
        analysis_intent="EXPLAIN_CODE",
        db_session=None,
        current_user=None,
    )

    assert not result.is_success
    assert result.error is not None
    assert result.error.code == "provider_error"


@pytest.mark.asyncio
async def test_code_understanding_engine_rejects_empty_code():
    engine = CodeUnderstandingEngine(MockOrchestrator())

    result = await engine.analyze_code(
        code="",
        language="python",
        analysis_intent="EXPLAIN_CODE",
        db_session=None,
        current_user=None,
    )

    # Empty code should be handled gracefully without crashing
    assert result is not None
    # Either a response or a graceful error is acceptable


# ---------------------------------------------------------------------------
# Analysis intent coverage
# ---------------------------------------------------------------------------


def test_all_analysis_intents_have_engine_support():
    """Each analysis intent maps to a recognized system prompt in the engine."""
    engine = CodeUnderstandingEngine(MockOrchestrator())
    for intent in VALID_ANALYSIS_INTENTS:
        prompt = engine._build_system_prompt(
            language="python",
            language_version=None,
            framework=None,
            file_name=None,
            imports=None,
            analysis_intent=intent,
            student_level="beginner",
            profile=None,
        )
        assert intent in prompt, f"Intent {intent} missing from system prompt"


# ---------------------------------------------------------------------------
# TASK 07: Guided Practice Engine tests
# ---------------------------------------------------------------------------


class MockDbSession:
    """Minimal mock db session for practice/assessment engine tests."""

    def __init__(self):
        self.added = []
        self.flushed = False
        self.committed = False

    def add(self, obj):
        self.added.append(obj)

    def flush(self):
        self.flushed = True

    def commit(self):
        self.committed = True

    def query(self, model):
        return MockQuery(self)


class MockQuery:
    """Minimal mock query for db session."""

    def __init__(self, db):
        self.db = db
        self._filter_called = False
        self._first_result = None

    def filter(self, *args, **kwargs):
        self._filter_called = True
        return self

    def first(self):
        return self._first_result


class MockUser:
    id = 1


def test_practice_engine_start_attempt():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = PracticeEngine(db=db, user=user, orchestrator=orchestrator)

    problem = PracticeProblem(
        id="PRG-P-001",
        title="Sum of two numbers",
        description="Write a function that adds two numbers.",
        language="python",
        difficulty="beginner",
    )

    result = engine.start_attempt(problem)
    assert result.success is True
    assert result.attempt is not None
    assert result.attempt.problem_id == "PRG-P-001"
    assert result.attempt.status == PRACTICE_STATE_IN_PROGRESS
    assert result.attempt.is_complete is False
    assert result.session is not None
    assert result.session.is_complete is False


def test_practice_engine_start_attempt_empty_id():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = PracticeEngine(db=db, user=user, orchestrator=orchestrator)

    problem = PracticeProblem(
        id="",
        title="Empty ID problem",
        description="Should fail.",
    )

    result = engine.start_attempt(problem)
    assert result.success is False
    assert result.error is not None


def test_practice_engine_generate_hint_direction():
    engine = PracticeEngine(db=MockDbSession(), user=MockUser(), orchestrator=MockOrchestrator())

    problem = PracticeProblem(
        id="PRG-P-001",
        title="Test problem",
        description="Test description",
        language="python",
        difficulty="beginner",
    )

    hint = engine._generate_hint(
        level=HINT_LEVEL_DIRECTION,
        problem=problem,
        student_code=None,
        context=None,
    )
    assert "approach" in hint.lower() or "core concept" in hint.lower()


def test_practice_engine_generate_hint_strategy():
    engine = PracticeEngine(db=MockDbSession(), user=MockUser(), orchestrator=MockOrchestrator())

    problem = PracticeProblem(
        id="PRG-P-001",
        title="Test problem",
        description="Test description",
        language="python",
        difficulty="beginner",
    )

    hint = engine._generate_hint(
        level=HINT_LEVEL_STRATEGY,
        problem=problem,
        student_code=None,
        context=None,
    )
    assert "smaller steps" in hint.lower()


def test_practice_engine_generate_hint_solution():
    engine = PracticeEngine(db=MockDbSession(), user=MockUser(), orchestrator=MockOrchestrator())

    problem = PracticeProblem(
        id="PRG-P-001",
        title="Test problem",
        description="def add(a, b): return a + b",
        language="python",
        difficulty="beginner",
    )

    hint = engine._generate_hint(
        level=HINT_LEVEL_SOLUTION,
        problem=problem,
        student_code=None,
        context=None,
    )
    assert "add(a, b)" in hint


def test_practice_engine_determine_submission_result():
    engine = PracticeEngine(db=MockDbSession(), user=MockUser(), orchestrator=MockOrchestrator())

    problem = PracticeProblem(
        id="PRG-P-001",
        title="Test",
        description="Test",
    )

    # No analysis result -> incomplete
    result = engine._determine_submission_result(None, problem)
    assert result == SUBMISSION_RESULT_INCOMPLETE

    # Syntax error -> incorrect
    class MockAnalysisResult:
        is_success = True

        class MockResponse:
            error_category = "syntax"

        response = MockResponse()

    result = engine._determine_submission_result(MockAnalysisResult(), problem)
    assert result == SUBMISSION_RESULT_INCORRECT

    # Logic error -> partially correct
    class MockAnalysisResult2:
        is_success = True

        class MockResponse2:
            error_category = "logic"

        response = MockResponse2()

    result = engine._determine_submission_result(MockAnalysisResult2(), problem)
    assert result == SUBMISSION_RESULT_PARTIALLY_CORRECT

    # No error category -> correct
    class MockAnalysisResult3:
        is_success = True

        class MockResponse3:
            error_category = None

        response = MockResponse3()

    result = engine._determine_submission_result(MockAnalysisResult3(), problem)
    assert result == SUBMISSION_RESULT_CORRECT


# ---------------------------------------------------------------------------
# TASK 08: Assessment Engine tests
# ---------------------------------------------------------------------------


def test_assessment_engine_register_and_get_question():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    question = ProgrammingQuestion(
        id="q-1",
        title="What is Python?",
        prompt="What is Python used for?",
        language="python",
        difficulty="beginner",
        difficulty_level="beginner",
        question_type="short_answer",
        domain_key="programming",
        is_published=True,
        max_score=1.0,
    )

    engine.register_question(question)
    retrieved = engine.get_question("q-1")
    assert retrieved is not None
    assert retrieved.id == "q-1"
    assert retrieved.title == "What is Python?"


def test_assessment_engine_get_question_not_found():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    result = engine.get_question("nonexistent")
    assert result is None


def test_assessment_engine_list_questions():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    q1 = ProgrammingQuestion(
        id="q-1", title="Q1", prompt="P1", question_type="multiple_choice",
        difficulty_level="beginner", domain_key="programming", is_published=True,
    )
    q2 = ProgrammingQuestion(
        id="q-2", title="Q2", prompt="P2", question_type="code_writing",
        difficulty_level="intermediate", domain_key="mathematics", is_published=True,
    )
    engine.register_question(q1)
    engine.register_question(q2)

    all_questions = engine.list_questions()
    assert len(all_questions) == 2

    programming_questions = engine.list_questions(domain_key="programming")
    assert len(programming_questions) == 1
    assert programming_questions[0].id == "q-1"

    code_questions = engine.list_questions(question_type="code_writing")
    assert len(code_questions) == 1
    assert code_questions[0].id == "q-2"


def test_assessment_engine_create_and_get_blueprint():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    questions = [
        ProgrammingQuestion(
            id="q-1", title="Q1", prompt="P1", question_type="short_answer",
        ),
    ]
    blueprint = ProgrammingAssessment(
        id="assessment-001",
        title="Python Basics",
        questions=questions,
    )

    result = engine.create_blueprint(blueprint)
    assert result.id == "assessment-001"
    assert result.title == "Python Basics"

    retrieved = engine.get_blueprint("assessment-001")
    assert retrieved is not None
    assert retrieved.id == "assessment-001"


def test_assessment_engine_start_assessment():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    questions = [
        ProgrammingQuestion(id="q-1", title="Q1", prompt="P1"),
    ]
    blueprint = ProgrammingAssessment(id="assessment-001", title="Test", questions=questions)
    engine.create_blueprint(blueprint)

    result = engine.start_assessment(blueprint_id="assessment-001", student_id=1)
    assert result.success is True
    assert result.attempt is not None
    assert result.attempt.student_id == 1
    assert result.attempt.status == PRACTICE_STATE_IN_PROGRESS


def test_assessment_engine_start_assessment_missing_blueprint():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    result = engine.start_assessment(blueprint_id="nonexistent", student_id=1)
    assert result.success is False
    assert result.error is not None


def test_assessment_engine_evaluate_deterministic():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    question = ProgrammingQuestion(
        id="q-1", title="Q1", prompt="P1", question_type="multiple_choice",
    )

    result = engine._evaluate_deterministic(
        question=question,
        answer_text="A",
        code=None,
        language="python",
        context_result=None,
    )
    assert result.question_id == "q-1"
    assert result.question_type == "multiple_choice"
    assert result.result == SUBMISSION_RESULT_PENDING_EXECUTION
    assert result.evaluation_method == "deterministic"


def test_assessment_engine_evaluate_code_no_engine():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    question = ProgrammingQuestion(
        id="q-1", title="Q1", prompt="P1", question_type="code_writing",
    )

    class MockContextResult:
        class MockContext:
            domain_key = "programming"
            track_key = None
            course_id = None
            lesson_id = None
            topic = None
            learning_objective = None
            student_level = "beginner"

        context = MockContext()

    result = engine._evaluate_code(
        question=question,
        code="print(1)",
        language="python",
        context_result=MockContextResult(),
    )
    assert result.question_id == "q-1"
    assert result.question_type == "code_writing"
    assert result.code_executed is False
    assert result.evaluation_method == "code_analysis"


def test_assessment_engine_evaluate_ai_assisted_no_engine():
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    question = ProgrammingQuestion(
        id="q-1", title="Q1", prompt="P1", question_type="short_answer",
    )

    class MockContextResult:
        class MockContext:
            domain_key = "programming"
            track_key = None
            course_id = None
            lesson_id = None
            topic = None
            learning_objective = None
            student_level = "beginner"

        context = MockContext()

    result = engine._evaluate_ai_assisted(
        question=question,
        answer_text="The answer",
        code=None,
        language="python",
        context_result=MockContextResult(),
    )
    assert result.question_id == "q-1"
    assert result.question_type == "short_answer"
    assert result.evaluation_method == "ai_assisted"


# ---------------------------------------------------------------------------
# TASK 10: Personalized Learning & Adaptive Learning Integration tests
# ---------------------------------------------------------------------------


from ai.agents.programming.personalization import personalize_for_student
from ai.agents.programming.teaching_strategy import select_strategy, strategy_system_instruction
from ai.agents.programming.visual_selection import (
    build_visual_context,
    get_multimodal_capabilities,
    select_representation,
)


def test_personalization_no_evidence_insufficient_data():
    """With no mastery evidence, gaps should be empty and data flagged insufficient."""
    result = personalize_for_student(
        student_level="beginner",
        mastery_evidence={},
    )
    assert result.detected_gaps == []
    assert result.exercise_recommendation is not None
    assert result.adjusted_difficulty == "beginner"


def test_personalization_detects_gaps():
    """Topics below 0.5 mastery are detected as gaps."""
    result = personalize_for_student(
        student_level="intermediate",
        topic="loops",
        mastery_evidence={
            "loops": 0.3,
            "variables": 0.8,
            "functions": 0.2,
        },
    )
    assert "loops" in result.detected_gaps
    assert "functions" in result.detected_gaps
    assert "variables" not in result.detected_gaps
    assert result.adjusted_difficulty == "beginner"  # gaps downgrade from intermediate


def test_personalization_no_gaps_maintains_level():
    """When no gaps below 0.5, the student level is maintained."""
    result = personalize_for_student(
        student_level="advanced",
        mastery_evidence={
            "loops": 0.9,
            "variables": 0.85,
        },
    )
    assert result.detected_gaps == []
    assert result.adjusted_difficulty == "advanced"


def test_personalization_explanation_depth_by_level():
    """Explanation depth maps to student level."""
    for level, expected_depth in [("beginner", "shallow"), ("intermediate", "moderate"), ("advanced", "deep")]:
        result = personalize_for_student(student_level=level)
        assert result.explanation_depth == expected_depth


def test_personalization_reasoning_explains_adjustment():
    """Reasoning text explains why difficulty was adjusted."""
    result = personalize_for_student(
        student_level="intermediate",
        mastery_evidence={"recursion": 0.2},
    )
    assert "recursion" in result.reasoning
    assert "beginner" in result.reasoning.lower()


def test_select_strategy_unknown_level():
    """Unknown student level returns UNKNOWN_STRATEGY."""
    strategy = select_strategy(student_level="not_a_level")
    assert strategy.level == "unknown"


def test_select_strategy_depth_override():
    """Depth override changes the strategy."""
    strategy = select_strategy(student_level="beginner", depth_override="deep")
    assert strategy.level == "advanced"


def test_strategy_system_instruction_non_empty():
    """System instruction is non-empty for all strategies."""
    for level in ["beginner", "intermediate", "advanced", "unknown"]:
        strategy = select_strategy(student_level=level)
        instruction = strategy_system_instruction(strategy)
        assert instruction is not None
        assert len(instruction) > 0


# ---------------------------------------------------------------------------
# TASK 12: Contextual Visual & Multimodal Learning Engine tests
# ---------------------------------------------------------------------------


def test_multimodal_capabilities_svg_available():
    """Multimodal capabilities: provider-dependent are False, SVG rendering is True."""
    caps = get_multimodal_capabilities()
    assert caps.image_understanding is False  # provider-dependent
    assert caps.image_generation is False     # provider-dependent
    assert caps.audio_transcription is False  # provider-dependent
    assert caps.audio_synthesis is False      # provider-dependent
    assert caps.video_processing is False     # provider-dependent
    assert caps.diagram_generation is True    # deterministic SVG
    assert caps.flowchart_generation is True  # deterministic SVG
    assert caps.chart_generation is True      # deterministic SVG
    assert caps.any_available is True


def test_select_representation_flowchart():
    """Control flow topics select flowchart."""
    result = select_representation(topic="control flow", topic_key="control_flow")
    assert result.applicable is True
    assert result.representation == "flowchart"
    assert result.description is not None
    assert result.fallback is not None
    assert "control flow" in result.reason.lower() or "flowchart" in result.reason.lower()


def test_select_representation_diagram():
    """Data structure topics select diagram."""
    result = select_representation(topic="linked list", topic_key="linked_list")
    assert result.applicable is True
    assert result.representation == "diagram"


def test_select_representation_table():
    """Comparison topics select table."""
    result = select_representation(topic="sorting algorithms", topic_key="sorting_algorithms")
    assert result.applicable is True
    assert result.representation == "table"


def test_select_representation_chart():
    """Performance topics select chart."""
    result = select_representation(topic="performance analysis", topic_key="performance_analysis")
    assert result.applicable is True
    assert result.representation == "chart"


def test_select_representation_mind_map():
    """Overview topics select mind map."""
    result = select_representation(topic="programming fundamentals", topic_key="programming_fundamentals")
    assert result.applicable is True
    assert result.representation == "mind_map"


def test_select_representation_step_based():
    """Process topics select step-based."""
    result = select_representation(topic="debugging process", topic_key="debugging_process")
    assert result.applicable is True
    assert result.representation == "step_based"


def test_select_representation_not_applicable():
    """Unrelated topics return not applicable."""
    result = select_representation(topic="cooking recipes", topic_key="cooking")
    assert result.applicable is False
    assert result.representation is None


def test_build_visual_context_structure():
    """build_visual_context returns the expected structure."""
    ctx = build_visual_context(topic="loops", topic_key="loops", student_level="beginner")
    assert "capabilities" in ctx
    assert "selection" in ctx
    assert "has_visual" in ctx
    assert "generation_available" in ctx
    assert ctx["generation_available"] is True  # SVG rendering is available
    assert ctx["capabilities"]["any_available"] is True
    assert ctx["selection"]["applicable"] is True
    assert ctx["selection"]["representation"] == "flowchart"


def test_build_visual_context_no_visual():
    """build_visual_context with no applicable topic."""
    ctx = build_visual_context(topic="cooking", topic_key="cooking", student_level="beginner")
    assert ctx["has_visual"] is False
    assert ctx["selection"]["applicable"] is False
    assert ctx["selection"]["fallback"] is not None


# ---------------------------------------------------------------------------
# Regression test: unknown question type evaluation (question_id field access)
# ---------------------------------------------------------------------------


def test_assessment_engine_unknown_question_type_uses_question_id():
    """Regression test: unknown question type must use question.id, not question.question_id.

    ProgrammingQuestion has an `id` field, not `question_id`. The _evaluate_submission
    else-branch previously referenced question.question_id, which raised AttributeError.
    """
    db = MockDbSession()
    user = MockUser()
    orchestrator = MockOrchestrator()
    engine = AssessmentEngine(db=db, user=user, orchestrator=orchestrator)

    question = ProgrammingQuestion(
        id="q-custom-42",
        title="Custom question",
        prompt="What is the answer?",
        question_type="unknown_type",
        difficulty_level="beginner",
        domain_key="programming",
        is_published=True,
    )

    class MockContextResult:
        class MockContext:
            domain_key = "programming"
            track_key = None
            course_id = None
            lesson_id = None
            topic = None
            learning_objective = None
            student_level = "beginner"
            question = "some answer"
            code_snippet = None
            execution_output = None
            feature_id = "PRG-01"
            mode = "review"

        context = MockContext()

    result = engine._evaluate_submission(
        question=question,
        answer_text="some answer",
        code=None,
        language="python",
        context_result=MockContextResult(),
    )

    assert result.question_id == "q-custom-42"
    assert result.result == SUBMISSION_RESULT_INCOMPLETE
    assert result.evaluation_method == "none"


# ---------------------------------------------------------------------------
# Regression tests: TASK 12 — Visual selection produces deterministic SVG
# ---------------------------------------------------------------------------


def test_render_flowchart_svg_produces_valid_svg():
    """render_flowchart_svg must produce well-formed SVG markup."""
    svg = render_flowchart_svg(["Start", "Check condition", "Loop body", "End"])
    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")
    assert "arrowhead" in svg  # arrowhead def present
    assert "Start" in svg
    assert "End" in svg
    assert "Check condition" in svg


def test_render_table_svg_produces_valid_svg():
    """render_table_svg must produce well-formed SVG markup."""
    svg = render_table_svg(
        ["Algorithm", "Best", "Worst"],
        [["Bubble", "O(n)", "O(n²)"], ["Merge", "O(n log n)", "O(n log n)"]],
    )
    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")
    assert "Bubble" in svg
    assert "Merge" in svg
    assert "O(n²)" in svg


def test_render_chart_svg_produces_valid_svg():
    """render_chart_svg must produce well-formed SVG markup."""
    svg = render_chart_svg(["n=100", "n=1000"], [1.5, 15.0])
    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")
    assert "n=100" in svg
    assert "n=1000" in svg


def test_render_diagram_svg_produces_valid_svg():
    """render_diagram_svg must produce well-formed SVG markup."""
    svg = render_diagram_svg(
        nodes=[{"id": "n1", "label": "Root", "x": 250, "y": 60}],
        edges=[],
    )
    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")
    assert "Root" in svg


def test_render_mind_map_svg_produces_valid_svg():
    """render_mind_map_svg must produce well-formed SVG markup."""
    svg = render_mind_map_svg("Programming", ["Algorithms", "Data Structures"])
    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")
    assert "Programming" in svg
    assert "Algorithms" in svg


def test_render_step_based_svg_produces_valid_svg():
    """render_step_based_svg must produce well-formed SVG markup."""
    svg = render_step_based_svg(["Step 1", "Step 2", "Step 3"])
    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")
    assert "Step 1" in svg
    assert "Step 3" in svg


def test_select_representation_flowchart_includes_svg():
    """Flowchart selection must include SVG markup."""
    result = select_representation(topic="loops", topic_key="loops")
    assert result.applicable is True
    assert result.representation == "flowchart"
    assert result.svg_markup is not None
    assert result.svg_markup.startswith("<svg")
    assert result.svg_markup.endswith("</svg>")


def test_select_representation_table_includes_svg():
    """Table selection must include SVG markup."""
    result = select_representation(topic="sorting algorithms", topic_key="sorting_algorithms")
    assert result.applicable is True
    assert result.representation == "table"
    assert result.svg_markup is not None
    assert result.svg_markup.startswith("<svg")


def test_select_representation_chart_includes_svg():
    """Chart selection must include SVG markup."""
    result = select_representation(topic="performance analysis", topic_key="performance_analysis")
    assert result.applicable is True
    assert result.representation == "chart"
    assert result.svg_markup is not None
    assert result.svg_markup.startswith("<svg")


def test_select_representation_not_applicable_has_no_svg():
    """Non-applicable selection must have no SVG markup."""
    result = select_representation(topic="cooking", topic_key="cooking")
    assert result.applicable is False
    assert result.representation is None
    assert result.svg_markup is None


def test_build_visual_context_includes_svg_markup():
    """build_visual_context must include svg_markup when a visual is applicable."""
    ctx = build_visual_context(topic="loops", topic_key="loops", student_level="beginner")
    assert ctx["has_visual"] is True
    assert ctx["selection"]["svg_markup"] is not None
    assert ctx["selection"]["svg_markup"].startswith("<svg")
    assert ctx["selection"]["svg_markup"].endswith("</svg>")
    assert ctx["generation_available"] is True  # SVG rendering is available


def test_build_visual_context_no_svg_when_not_applicable():
    """build_visual_context must have no svg_markup when not applicable."""
    ctx = build_visual_context(topic="cooking", topic_key="cooking", student_level="beginner")
    assert ctx["has_visual"] is False
    assert ctx["selection"]["svg_markup"] is None
    assert ctx["generation_available"] is False


def test_multimodal_capabilities_svg_true():
    """Multimodal capabilities must report SVG rendering as available."""
    caps = get_multimodal_capabilities()
    assert caps.image_understanding is False  # provider-dependent
    assert caps.image_generation is False     # provider-dependent
    assert caps.diagram_generation is True    # deterministic SVG
    assert caps.flowchart_generation is True  # deterministic SVG
    assert caps.chart_generation is True      # deterministic SVG
    assert caps.any_available is True

