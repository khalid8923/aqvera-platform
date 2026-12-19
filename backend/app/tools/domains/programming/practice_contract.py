"""Practice engine contracts (import-compatibility stubs).

Defines the data structures and constants imported by
``ai/agents/programming/practice_engine.py`` and
``ai/agents/programming/assessment_engine.py`` so the Programming AI agent
package imports cleanly.

These are minimal data-contract stubs. The practice-session state machine,
hint delivery, and submission evaluation logic lives in
``ai/agents/programming/practice_engine.py`` (TASK 07), which is out of
scope for Phase 2.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional


# ---------------------------------------------------------------------------
# Practice session states
# ---------------------------------------------------------------------------

PRACTICE_STATE_NOT_STARTED = "not_started"
PRACTICE_STATE_IN_PROGRESS = "in_progress"
PRACTICE_STATE_COMPLETED = "completed"
PRACTICE_STATE_ABANDONED = "abandoned"


# ---------------------------------------------------------------------------
# Practice types
# ---------------------------------------------------------------------------

PRACTICE_TYPE_CODE_COMPLETION = "code_completion"
PRACTICE_TYPE_DEBUGGING = "debugging"
PRACTICE_TYPE_FEATURE_IMPLEMENTATION = "feature_implementation"
PRACTICE_TYPE_ALGORITHM_PROBLEM = "algorithm_problem"
PRACTICE_TYPE_CONCEPT_APPLICATION = "concept_application"


# ---------------------------------------------------------------------------
# Hint levels
# ---------------------------------------------------------------------------

HINT_LEVEL_DIRECTION = "direction"
HINT_LEVEL_STRATEGY = "strategy"
HINT_LEVEL_SPECIFIC = "specific"
HINT_LEVEL_IMPLEMENTATION = "implementation"
HINT_LEVEL_SOLUTION = "solution"

HINT_LEVEL_ORDER: List[str] = [
    HINT_LEVEL_DIRECTION,
    HINT_LEVEL_STRATEGY,
    HINT_LEVEL_SPECIFIC,
    HINT_LEVEL_IMPLEMENTATION,
    HINT_LEVEL_SOLUTION,
]

VALID_HINT_LEVELS: set[str] = set(HINT_LEVEL_ORDER)


# ---------------------------------------------------------------------------
# Submission results
# ---------------------------------------------------------------------------

SUBMISSION_RESULT_CORRECT = "correct"
SUBMISSION_RESULT_PARTIALLY_CORRECT = "partially_correct"
SUBMISSION_RESULT_INCORRECT = "incorrect"
SUBMISSION_RESULT_INCOMPLETE = "incomplete"
SUBMISSION_RESULT_PENDING_EXECUTION = "pending_execution"

VALID_SUBMISSION_RESULTS: set[str] = {
    SUBMISSION_RESULT_CORRECT,
    SUBMISSION_RESULT_PARTIALLY_CORRECT,
    SUBMISSION_RESULT_INCORRECT,
    SUBMISSION_RESULT_INCOMPLETE,
    SUBMISSION_RESULT_PENDING_EXECUTION,
}


# ---------------------------------------------------------------------------
# Data contracts
# ---------------------------------------------------------------------------


@dataclass
class PracticeProblem:
    id: str
    title: str
    description: str
    language: str = "python"
    difficulty: str = "beginner"
    tags: List[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class PracticeAttempt:
    attempt_id: int
    problem_id: str
    student_id: int
    status: str = PRACTICE_STATE_NOT_STARTED
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    last_submitted_at: Optional[str] = None
    hint_level_reached: int = 0
    is_complete: bool = False
    final_result: Optional[str] = None
    total_submissions: int = 0
    total_hint_requests: int = 0


@dataclass
class PracticeSession:
    attempt: PracticeAttempt
    problem: PracticeProblem
    submissions: List[PracticeSubmission] = field(default_factory=list)
    feedback_history: List[SubmissionFeedback] = field(default_factory=list)
    hint_history: List[str] = field(default_factory=list)
    is_complete: bool = False


@dataclass
class PracticeSubmission:
    attempt_id: int
    code: str
    language: str = "python"
    submission_index: int = 0
    submitted_at: Optional[str] = None


@dataclass
class SubmissionFeedback:
    attempt_id: int
    submission_index: int
    result: str = SUBMISSION_RESULT_PENDING_EXECUTION
    feedback_text: str = ""
    confirmed_findings: List[str] = field(default_factory=list)
    potential_issues: List[str] = field(default_factory=list)
    suggested_fix: Optional[str] = None
    corrected_code: Optional[str] = None
    code_executed: bool = False
    execution_required: bool = False
    learning_point: Optional[str] = None
    next_step: Optional[str] = None
    assumptions: List[str] = field(default_factory=list)
    evidence_type: str = "uncertain"


@dataclass
class HintRequest:
    problem_id: str
    current_code: str
    hint_level: str = HINT_LEVEL_DIRECTION


@dataclass
class HintResponse:
    hint: str
    next_level: Optional[str] = None
    level: str = HINT_LEVEL_DIRECTION


__all__: List[str] = [
    "PRACTICE_STATE_NOT_STARTED",
    "PRACTICE_STATE_IN_PROGRESS",
    "PRACTICE_STATE_COMPLETED",
    "PRACTICE_STATE_ABANDONED",
    "PRACTICE_TYPE_CODE_COMPLETION",
    "PRACTICE_TYPE_DEBUGGING",
    "PRACTICE_TYPE_FEATURE_IMPLEMENTATION",
    "PRACTICE_TYPE_ALGORITHM_PROBLEM",
    "PRACTICE_TYPE_CONCEPT_APPLICATION",
    "HINT_LEVEL_DIRECTION",
    "HINT_LEVEL_STRATEGY",
    "HINT_LEVEL_SPECIFIC",
    "HINT_LEVEL_IMPLEMENTATION",
    "HINT_LEVEL_SOLUTION",
    "HINT_LEVEL_ORDER",
    "VALID_HINT_LEVELS",
    "SUBMISSION_RESULT_CORRECT",
    "SUBMISSION_RESULT_PARTIALLY_CORRECT",
    "SUBMISSION_RESULT_INCORRECT",
    "SUBMISSION_RESULT_INCOMPLETE",
    "SUBMISSION_RESULT_PENDING_EXECUTION",
    "VALID_SUBMISSION_RESULTS",
    "PracticeProblem",
    "PracticeAttempt",
    "PracticeSession",
    "PracticeSubmission",
    "SubmissionFeedback",
    "HintRequest",
    "HintResponse",
]
