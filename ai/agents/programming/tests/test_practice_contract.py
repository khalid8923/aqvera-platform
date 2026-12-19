"""Tests for the Programming Practice Contract models."""

import pytest

from app.tools.domains.programming.practice_contract import (
    PracticeProblem,
    PracticeAttempt,
    PracticeSession,
    PracticeSubmission,
    SubmissionFeedback,
    HintRequest,
    HintResponse,
    PRACTICE_STATE_NOT_STARTED,
    PRACTICE_STATE_IN_PROGRESS,
    PRACTICE_STATE_COMPLETED,
    PRACTICE_STATE_ABANDONED,
    PRACTICE_TYPE_CODE_COMPLETION,
    PRACTICE_TYPE_DEBUGGING,
    PRACTICE_TYPE_FEATURE_IMPLEMENTATION,
    PRACTICE_TYPE_ALGORITHM_PROBLEM,
    PRACTICE_TYPE_CONCEPT_APPLICATION,
    HINT_LEVEL_DIRECTION,
    HINT_LEVEL_STRATEGY,
    HINT_LEVEL_SPECIFIC,
    HINT_LEVEL_IMPLEMENTATION,
    HINT_LEVEL_SOLUTION,
    SUBMISSION_RESULT_CORRECT,
    SUBMISSION_RESULT_PARTIALLY_CORRECT,
    SUBMISSION_RESULT_INCORRECT,
    SUBMISSION_RESULT_INCOMPLETE,
    SUBMISSION_RESULT_PENDING_EXECUTION,
    VALID_SUBMISSION_RESULTS,
    VALID_HINT_LEVELS,
    VALID_PRACTICE_STATES,
    VALID_PRACTICE_TYPES,
    HINT_LEVEL_ORDER,
)


# ---------------------------------------------------------------------------
# PracticeProblem Tests
# ---------------------------------------------------------------------------

def test_practice_problem_minimal():
    """A minimal PracticeProblem should be accepted."""
    problem = PracticeProblem(
        problem_id="PRG-P-001",
        title="FizzBuzz",
        description="Write a function that prints numbers from 1 to 100, "
        "but for multiples of three print 'Fizz' instead of the number "
        "and for multiples of five print 'Buzz'.",
    )
    assert problem.problem_id == "PRG-P-001"
    assert problem.title == "FizzBuzz"
    assert problem.problem_type == PRACTICE_TYPE_CODE_COMPLETION
    assert problem.difficulty_level == "beginner"
    assert problem.language == "python"
    assert problem.is_published is False
    assert problem.is_archived is False
    assert problem.solution_available is False
    assert problem.max_hints == 4


def test_practice_problem_full():
    """A full PracticeProblem with all fields should be accepted."""
    problem = PracticeProblem(
        problem_id="PRG-P-042",
        title="Binary Search",
        description="Implement binary search on a sorted array.",
        problem_type=PRACTICE_TYPE_ALGORITHM_PROBLEM,
        difficulty_level="intermediate",
        language="python",
        language_version="3.11",
        framework=None,
        file_name="binary_search.py",
        starter_code="def binary_search(arr, target):\n    pass",
        required_function_signature="def binary_search(arr: list, target: int) -> int:",
        input_description="A sorted list of integers and a target value.",
        output_description="The index of the target, or -1 if not found.",
        constraints="Array length up to 10^6, values between -10^9 and 10^9.",
        examples=[{"input": [1, 2, 3, 4, 5], "target": 3, "output": 2}],
        sample_inputs=["[1, 2, 3, 4, 5], 3"],
        sample_outputs=["2"],
        learning_objective="Implement binary search algorithm.",
        prerequisite_concepts=["arrays", "loops", "conditionals"],
        expected_skills=["binary search", "algorithmic thinking"],
        evaluation_rubric="Correctly finds target index, handles edge cases.",
        estimated_minutes=30,
        max_hints=3,
        solution_available=True,
        is_published=True,
        is_archived=False,
        domain_key="programming",
        track_key="computer-science-fundamentals",
        course_id=1,
        lesson_id=5,
        topic_id=10,
    )
    assert problem.problem_id == "PRG-P-042"
    assert problem.difficulty_level == "intermediate"
    assert problem.language == "python"
    assert problem.max_hints == 3
    assert problem.solution_available is True
    assert problem.is_published is True


def test_practice_problem_invalid_id():
    """Invalid problem ID should be rejected."""
    import pytest
    try:
        PracticeProblem(
            problem_id="INVALID",
            title="Test",
            description="Test description",
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


def test_practice_problem_empty_title_rejected():
    """Empty title should be rejected."""
    import pytest
    try:
        PracticeProblem(
            problem_id="PRG-P-001",
            title="",
            description="Test description",
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


def test_all_problem_types_valid():
    """All problem types should be in VALID_PRACTICE_TYPES."""
    types = [
        PRACTICE_TYPE_CODE_COMPLETION,
        PRACTICE_TYPE_DEBUGGING,
        PRACTICE_TYPE_FEATURE_IMPLEMENTATION,
        PRACTICE_TYPE_ALGORITHM_PROBLEM,
        PRACTICE_TYPE_CONCEPT_APPLICATION,
    ]
    for pt in types:
        assert pt in VALID_PRACTICE_TYPES


# ---------------------------------------------------------------------------
# PracticeAttempt Tests
# ---------------------------------------------------------------------------

def test_practice_attempt_minimal():
    """A minimal PracticeAttempt should be accepted."""
    attempt = PracticeAttempt(
        attempt_id=1,
        problem_id="PRG-P-001",
        student_id=42,
    )
    assert attempt.attempt_id == 1
    assert attempt.problem_id == "PRG-P-001"
    assert attempt.student_id == 42
    assert attempt.status == PRACTICE_STATE_IN_PROGRESS
    assert attempt.is_complete is False
    assert attempt.total_submissions == 0
    assert attempt.total_hint_requests == 0


def test_practice_attempt_full():
    """A full PracticeAttempt should be accepted."""
    attempt = PracticeAttempt(
        attempt_id=5,
        problem_id="PRG-P-001",
        student_id=42,
        status=PRACTICE_STATE_COMPLETED,
        started_at="2026-12-17T10:00:00Z",
        completed_at="2026-12-17T10:30:00Z",
        last_submitted_at="2026-12-17T10:25:00Z",
        hint_level_reached=2,
        is_complete=True,
        final_result=SUBMISSION_RESULT_CORRECT,
        total_submissions=3,
        total_hint_requests=2,
    )
    assert attempt.attempt_id == 5
    assert attempt.is_complete is True
    assert attempt.final_result == SUBMISSION_RESULT_CORRECT
    assert attempt.total_submissions == 3
    assert attempt.total_hint_requests == 2


def test_practice_attempt_invalid_id():
    """Invalid problem ID should be rejected."""
    import pytest
    try:
        PracticeAttempt(
            attempt_id=1,
            problem_id="INVALID",
            student_id=42,
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


def test_all_practice_states_valid():
    """All practice states should be valid."""
    states = [
        PRACTICE_STATE_NOT_STARTED,
        PRACTICE_STATE_IN_PROGRESS,
        PRACTICE_STATE_COMPLETED,
        PRACTICE_STATE_ABANDONED,
    ]
    for state in states:
        assert state in VALID_PRACTICE_STATES


# ---------------------------------------------------------------------------
# PracticeSubmission Tests
# ---------------------------------------------------------------------------

def test_practice_submission_minimal():
    """A minimal PracticeSubmission should be accepted."""
    submission = PracticeSubmission(
        attempt_id=1,
        code="print('hello')",
        language="python",
        submission_index=0,
    )
    assert submission.attempt_id == 1
    assert submission.code == "print('hello')"
    assert submission.language == "python"
    assert submission.submission_index == 0


def test_practice_submission_empty_code_rejected():
    """Empty code should be rejected."""
    import pytest
    try:
        PracticeSubmission(
            attempt_id=1,
            code="",
            language="python",
            submission_index=0,
        )
        assert False, "Expected ValidationError"
    except Exception:
        pass


# ---------------------------------------------------------------------------
# HintRequest Tests
# ---------------------------------------------------------------------------

def test_hint_request_minimal():
    """A minimal HintRequest should be accepted."""
    request = HintRequest(
        attempt_id=1,
        problem_id="PRG-P-001",
    )
    assert request.attempt_id == 1
    assert request.problem_id == "PRG-P-001"
    assert request.current_hint_level == 0
    assert request.student_code is None
    assert request.context is None


def test_hint_request_with_code():
    """HintRequest with student code should be accepted."""
    request = HintRequest(
        attempt_id=1,
        problem_id="PRG-P-001",
        student_code="def foo():\n    pass",
        current_hint_level=1,
        requested_level=2,
        context="Stuck on the loop logic.",
    )
    assert request.student_code == "def foo():\n    pass"
    assert request.current_hint_level == 1
    assert request.requested_level == 2
    assert request.context == "Stuck on the loop logic."


# ---------------------------------------------------------------------------
# HintResponse Tests
# ---------------------------------------------------------------------------

def test_hint_response_minimal():
    """A minimal HintResponse should be accepted."""
    response = HintResponse(
        hint_level=1,
        hint_text="Think about using a loop.",
        next_level_available=True,
    )
    assert response.hint_level == 1
    assert response.hint_text == "Think about using a loop."
    assert response.can_request_next is True
    assert response.next_level_available is True
    assert response.solution_available is False
    assert response.reveals_solution is False
    assert response.is_final_hint is False


def test_hint_response_final_hint():
    """A final hint response should have is_final_hint=True."""
    response = HintResponse(
        hint_level=5,
        hint_text="Here is the complete solution...",
        can_request_next=False,
        next_level_available=False,
        solution_available=True,
        reveals_solution=True,
        is_final_hint=True,
    )
    assert response.hint_level == 5
    assert response.reveals_solution is True
    assert response.is_final_hint is True


# ---------------------------------------------------------------------------
# SubmissionFeedback Tests
# ---------------------------------------------------------------------------

def test_submission_feedback_minimal():
    """A minimal SubmissionFeedback should be accepted."""
    feedback = SubmissionFeedback(
        attempt_id=1,
        submission_index=0,
        result=SUBMISSION_RESULT_CORRECT,
        feedback_text="Correct solution!",
    )
    assert feedback.attempt_id == 1
    assert feedback.submission_index == 0
    assert feedback.result == SUBMISSION_RESULT_CORRECT
    assert feedback.feedback_text == "Correct solution!"
    assert feedback.code_executed is False


def test_submission_feedback_with_correction():
    """Feedback with correction should be accepted."""
    feedback = SubmissionFeedback(
        attempt_id=1,
        submission_index=0,
        result=SUBMISSION_RESULT_INCORRECT,
        feedback_text="Your loop condition is off by one.",
        suggested_fix="Change '<' to '<=' in the loop condition.",
        corrected_code="for i in range(len(arr)):\n    pass",
        code_executed=False,
        execution_required=True,
    )
    assert feedback.suggested_fix == "Change '<' to '<=' in the loop condition."
    assert feedback.corrected_code == "for i in range(len(arr)):\n    pass"
    assert feedback.code_executed is False
    assert feedback.execution_required is True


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
# PracticeSession Tests
# ---------------------------------------------------------------------------

def test_practice_session_minimal():
    """A minimal PracticeSession should be accepted."""
    attempt = PracticeAttempt(
        attempt_id=1,
        problem_id="PRG-P-001",
        student_id=42,
    )
    problem = PracticeProblem(
        problem_id="PRG-P-001",
        title="Test Problem",
        description="A test problem.",
    )
    session = PracticeSession(
        attempt=attempt,
        problem=problem,
    )
    assert session.attempt is attempt
    assert session.problem is problem
    assert session.is_complete is False
    assert session.submissions == []
    assert session.feedback_history == []
    assert session.hint_history == []


def test_practice_session_full():
    """A full PracticeSession should be accepted."""
    attempt = PracticeAttempt(
        attempt_id=1,
        problem_id="PRG-P-001",
        student_id=42,
        is_complete=True,
        final_result=SUBMISSION_RESULT_CORRECT,
    )
    problem = PracticeProblem(
        problem_id="PRG-P-001",
        title="Test Problem",
        description="A test problem.",
    )
    submission = PracticeSubmission(
        attempt_id=1,
        code="print('hello')",
        language="python",
        submission_index=0,
    )
    feedback = SubmissionFeedback(
        attempt_id=1,
        submission_index=0,
        result=SUBMISSION_RESULT_CORRECT,
        feedback_text="Great job!",
    )
    hint = HintResponse(
        hint_level=1,
        hint_text="Think about using a loop.",
    )
    session = PracticeSession(
        attempt=attempt,
        problem=problem,
        submissions=[submission],
        feedback_history=[feedback],
        hint_history=[hint],
        is_complete=True,
        final_result=SUBMISSION_RESULT_CORRECT,
    )
    assert session.is_complete is True
    assert len(session.submissions) == 1
    assert len(session.feedback_history) == 1
    assert len(session.hint_history) == 1


# ---------------------------------------------------------------------------
# HintLevel Tests
# ---------------------------------------------------------------------------

def test_hint_level_order():
    """Hint levels should be ordered correctly."""
    assert HINT_LEVEL_ORDER[HINT_LEVEL_DIRECTION] == 1
    assert HINT_LEVEL_ORDER[HINT_LEVEL_STRATEGY] == 2
    assert HINT_LEVEL_ORDER[HINT_LEVEL_SPECIFIC] == 3
    assert HINT_LEVEL_ORDER[HINT_LEVEL_IMPLEMENTATION] == 4
    assert HINT_LEVEL_ORDER[HINT_LEVEL_SOLUTION] == 5


def test_all_hint_levels_valid():
    """All hint levels should be valid."""
    levels = [
        HINT_LEVEL_DIRECTION,
        HINT_LEVEL_STRATEGY,
        HINT_LEVEL_SPECIFIC,
        HINT_LEVEL_IMPLEMENTATION,
        HINT_LEVEL_SOLUTION,
    ]
    for level in levels:
        assert level in VALID_HINT_LEVELS

