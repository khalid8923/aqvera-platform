# Read current programming.py content
with open('backend/app/tools/domains/programming.py', 'r') as f:
    programming_content = f.read()

# Practice contract content
practice_content = '''"""Practice contract for AQVERA's Programming domain.

Defines standardized metadata formats for practice problems,
lessons, modules, courses, and assessments.
"""

from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


# ---------------------------------------------------------------------------
# Practice Session States
# ---------------------------------------------------------------------------

PRACTICE_STATE_NOT_STARTED = "not_started"
PRACTICE_STATE_IN_PROGRESS = "in_progress"
PRACTICE_STATE_COMPLETED = "completed"
PRACTICE_STATE_ABANDONED = "abandoned"

VALID_PRACTICE_STATES = {
    PRACTICE_STATE_NOT_STARTED,
    PRACTICE_STATE_IN_PROGRESS,
    PRACTICE_STATE_COMPLETED,
    PRACTICE_STATE_ABANDONED,
}

# ---------------------------------------------------------------------------
# Practice Problem Types
# ---------------------------------------------------------------------------

PRACTICE_TYPE_CODE_COMPLETION = "code_completion"
PRACTICE_TYPE_DEBUGGING = "debugging"
PRACTICE_TYPE_FEATURE_IMPLEMENTATION = "feature_implementation"
PRACTICE_TYPE_ALGORITHM_PROBLEM = "algorithm_problem"
PRACTICE_TYPE_CONCEPT_APPLICATION = "concept_application"

VALID_PRACTICE_TYPES = {
    PRACTICE_TYPE_CODE_COMPLETION,
    PRACTICE_TYPE_DEBUGGING,
    PRACTICE_TYPE_FEATURE_IMPLEMENTATION,
    PRACTICE_TYPE_ALGORITHM_PROBLEM,
    PRACTICE_TYPE_CONCEPT_APPLICATION,
}

# ---------------------------------------------------------------------------
# Hint Levels
# ---------------------------------------------------------------------------

HINT_LEVEL_DIRECTION = "direction"
HINT_LEVEL_STRATEGY = "strategy"
HINT_LEVEL_SPECIFIC = "specific"
HINT_LEVEL_IMPLEMENTATION = "implementation"
HINT_LEVEL_SOLUTION = "solution"

VALID_HINT_LEVELS = {
    HINT_LEVEL_DIRECTION,
    HINT_LEVEL_STRATEGY,
    HINT_LEVEL_SPECIFIC,
    HINT_LEVEL_IMPLEMENTATION,
    HINT_LEVEL_SOLUTION,
}

HINT_LEVEL_ORDER = {
    HINT_LEVEL_DIRECTION: 1,
    HINT_LEVEL_STRATEGY: 2,
    HINT_LEVEL_SPECIFIC: 3,
    HINT_LEVEL_IMPLEMENTATION: 4,
    HINT_LEVEL_SOLUTION: 5,
}

# ---------------------------------------------------------------------------
# Submission Result States
# ---------------------------------------------------------------------------

SUBMISSION_RESULT_CORRECT = "correct"
SUBMISSION_RESULT_PARTIALLY_CORRECT = "partially_correct"
SUBMISSION_RESULT_INCORRECT = "incorrect"
SUBMISSION_RESULT_INCOMPLETE = "incomplete"
SUBMISSION_RESULT_PENDING_EXECUTION = "pending_execution"

VALID_SUBMISSION_RESULTS = {
    SUBMISSION_RESULT_CORRECT,
    SUBMISSION_RESULT_PARTIALLY_CORRECT,
    SUBMISSION_RESULT_INCORRECT,
    SUBMISSION_RESULT_INCOMPLETE,
    SUBMISSION_RESULT_PENDING_EXECUTION,
}


# ---------------------------------------------------------------------------
# Practice Problem Contract
# ---------------------------------------------------------------------------


class PracticeProblem(BaseModel):
    """A programming practice problem definition."""

    problem_id: str = Field(
        ...,
        pattern=r"^PRG-P-\d{3}$",
        description="Stable problem identifier (e.g., PRG-P-001).",
    )
    title: str = Field(..., min_length=1, description="Human-readable problem title.")
    description: str = Field(
        ...,
        min_length=1,
        description="Full problem statement describing what to build or fix.",
    )
    problem_type: str = Field(
        default=PRACTICE_TYPE_CODE_COMPLETION,
        pattern=r"^(code_completion|debugging|feature_implementation|algorithm_problem|concept_application)$",
        description="Type of practice problem.",
    )
    difficulty_level: str = Field(
        default="beginner",
        pattern=r"^(beginner|intermediate|advanced)$",
        description="Estimated difficulty level.",
    )
    language: str = Field(
        default="python",
        pattern=r"^[a-zA-Z0-9_+-]+$",
        description="Programming language for the solution.",
    )
    language_version: Optional[str] = Field(
        default=None,
        description="Language version when known (e.g., '3.11', 'ES2022').",
    )
    framework: Optional[str] = Field(
        default=None,
        description="Framework or runtime when relevant (e.g., 'django', 'react').",
    )
    starter_code: Optional[str] = Field(
        default=None,
        description="Optional starter code that students can modify.",
    )
    required_function_signature: Optional[str] = Field(
        default=None,
        description="Required function signature where applicable.",
    )
    input_description: Optional[str] = Field(
        default=None,
        description="Description of expected input format.",
    )
    output_description: Optional[str] = Field(
        default=None,
        description="Description of expected output format.",
    )
    constraints: Optional[str] = Field(
        default=None,
        description="Problem constraints (time, space, input size, etc.).",
    )
    examples: Optional[List[Dict[str, Any]]] = Field(
        default_factory=list,
        description="Example inputs and outputs.",
    )
    sample_inputs: Optional[List[str]] = Field(
        default_factory=list,
        description="Sample input strings for testing.",
    )
    sample_outputs: Optional[List[str]] = Field(
        default_factory=list,
        description="Sample output strings for testing.",
    )
    learning_objective: Optional[str] = Field(
        default=None,
        description="What the student should learn from this problem.",
    )
    prerequisite_concepts: Optional[List[str]] = Field(
        default_factory=list,
        description="Concepts the student should know before attempting.",
    )
    expected_skills: Optional[List[str]] = Field(
        default_factory=list,
        description="Skills practiced by this question.",
    )
    evaluation_rubric: Optional[str] = Field(
        default=None,
        description="Evaluation criteria for assessing solutions.",
    )
    estimated_minutes: Optional[int] = Field(
        default=None,
        ge=0,
        description="Estimated time to complete in minutes.",
    )
    max_hints: Optional[int] = Field(
        default=4,
        ge=0,
        le=5,
        description="Maximum hint level available (1-5).",
    )
    solution_available: bool = Field(
        default=False,
        description="Whether a complete solution can be revealed.",
    )
    is_published: bool = Field(
        default=False,
        description="Whether this problem is visible to students.",
    )
    is_archived: bool = Field(
        default=False,
        description="Whether this problem is archived.",
    )

    # Academic context
    domain_key: str = Field(
        default="programming", pattern=r"^programming$"
    )
    track_key: Optional[str] = Field(
        default=None, description="Associated track key, if any."
    )
    course_id: Optional[int] = Field(
        default=None, description="Course ID, if in course context."
    )
    lesson_id: Optional[int] = Field(
        default=None, description="Lesson ID, if in lesson context."
    )
    topic_id: Optional[int] = Field(
        default=None, description="Topic ID, if in topic context."
    )

    @field_validator("problem_id")
    @classmethod
    def _validate_problem_id(cls, v: str) -> str:
        import re

        if not re.fullmatch(r"PRG-P-\d{3}", v):
            raise ValueError(
                f"Invalid problem ID '{v}'. Expected format PRG-P-NNN (e.g., PRG-P-001)."
            )
        return v

    @field_validator("difficulty_level")
    @classmethod
    def _validate_difficulty(cls, v: str) -> str:
        if v not in VALID_DIFFICULTY_LEVELS:
            raise ValueError(
                f"Invalid difficulty level '{v}'. Expected 'beginner', 'intermediate', or 'advanced'."
            )
        return v

    @field_validator("problem_type")
    @classmethod
    def _validate_problem_type(cls, v: str) -> str:
        if v not in VALID_PRACTICE_TYPES:
            raise ValueError(f"Invalid problem type '{v}'.")
        return v


# ---------------------------------------------------------------------------
# Practice Attempt Contract
# ---------------------------------------------------------------------------


class PracticeAttempt(BaseModel):
    """A student's attempt at a practice problem.

    Represents a single submission or work session on a problem.
    Attempts are linked to students and problems through shared persistence services.
    """

    attempt_id: Optional[int] = Field(
        default=None, description="Stable attempt identifier (assigned on creation)."
    )
    problem_id: str = Field(
        ..., pattern=r"^PRG-P-\d{3}$", description="Problem being attempted."
    )
    student_id: int = Field(..., description="ID of the student making the attempt.")
    status: str = Field(
        default=PRACTICE_STATE_IN_PROGRESS,
        pattern=r"^(not_started|in_progress|completed|abandoned)$",
        description="Current attempt status.",
    )
    started_at: Optional[str] = Field(
        default=None, description="Timestamp when the attempt was started."
    )
    completed_at: Optional[str] = Field(
        default=None, description="Timestamp when the attempt was completed."
    )
    last_submitted_at: Optional[str] = Field(
        default=None, description="Timestamp of the most recent submission."
    )
    hint_level_reached: int = Field(
        default=0,
        ge=0,
        le=5,
        description="Highest hint level the student has viewed.",
    )
    is_complete: bool = Field(
        default=False,
        description="Whether the problem has been solved correctly.",
    )
    final_result: Optional[str] = Field(
        default=None,
        pattern=r"^(correct|partially_correct|incorrect|incomplete|pending_execution)$",
        description="Final evaluation result for completed attempts.",
    )
    total_submissions: int = Field(
        default=0,
        ge=0,
        description="Number of submissions made.",
    )
    total_hint_requests: int = Field(
        default=0,
        ge=0,
        description="Number of hint requests made.",
    )


# ---------------------------------------------------------------------------
# Practice Submission Contract
# ---------------------------------------------------------------------------


class PracticeSubmission(BaseModel):
    """A single code submission within a practice attempt."""

    attempt_id: int = Field(..., description="ID of the attempt this belongs to.")
    code: str = Field(..., min_length=1, description="Student-submitted code.")
    language: str = Field(default="python", description="Programming language used.")
    submission_index: int = Field(
        ..., ge=0, description="Sequential submission number."
    )
    submitted_at: Optional[str] = Field(
        default=None, description="Timestamp of submission."
    )


# ---------------------------------------------------------------------------
# Hint Request/Response Contract
# ---------------------------------------------------------------------------


class HintRequest(BaseModel):
    """Request for a progressive hint."""

    attempt_id: int = Field(..., description="ID of the practice attempt.")
    problem_id: str = Field(
        ..., pattern=r"^PRG-P-\d{3}$", description="Problem being worked on."
    )
    student_code: Optional[str] = Field(
        default=None,
        description="Student's current code, if any.",
    )
    current_hint_level: int = Field(
        default=0,
        ge=0,
        le=5,
        description="Current hint level the student is at.",
    )
    requested_level: Optional[int] = Field(
        default=None,
        ge=1,
        le=5,
        description="Specific hint level requested (if any).",
    )
    context: Optional[str] = Field(
        default=None,
        description="Additional context about what the student is stuck on.",
    )


class HintResponse(BaseModel):
    """Response containing a progressive hint."""

    hint_level: int = Field(..., ge=1, le=5, description="Hint level provided.")
    hint_text: str = Field(..., min_length=1, description="The hint content.")
    can_request_next: bool = Field(
        default=True,
        description="Whether another hint can be requested.",
    )
    next_level_available: bool = Field(
        default=False,
        description="Whether the next hint level is available.",
    )
    solution_available: bool = Field(
        default=False,
        description="Whether a complete solution can be revealed.",
    )
    reveals_solution: bool = Field(
        default=False,
        description="Whether this hint reveals the complete solution.",
    )
    is_final_hint: bool = Field(
        default=False,
        description="Whether this is the last available hint.",
    )


# ---------------------------------------------------------------------------
# Submission Feedback Contract
# ---------------------------------------------------------------------------


class SubmissionFeedback(BaseModel):
    """Feedback on a student submission."""

    attempt_id: int = Field(..., description="ID of the practice attempt.")
    submission_index: int = Field(
        ..., ge=0, description="Sequential submission number."
    )
    result: str = Field(
        ...,
        pattern=r"^(correct|partially_correct|incorrect|incomplete|pending_execution)$",
        description="Evaluation result.",
    )
    feedback_text: str = Field(
        ..., min_length=1, description="Educational feedback message."
    )
    confirmed_findings: List[str] = Field(
        default_factory=list,
        description="Confirmed issues found in the submission.",
    )
    potential_issues: List[str] = Field(
        default_factory=list,
        description="Potential issues that need verification.",
    )
    suggested_fix: Optional[str] = Field(
        default=None, description="Suggested code fix, if applicable."
    )
    corrected_code: Optional[str] = Field(
        default=None, description="Corrected code snippet, if applicable."
    )
    code_executed: bool = Field(
        default=False,
        description="True only if code was actually executed in a sandbox.",
    )
    execution_required: bool = Field(
        default=False,
        description="True if actual execution is needed to verify correctness.",
    )
    learning_point: Optional[str] = Field(
        default=None, description="Educational takeaway from this feedback."
    )
    next_step: Optional[str] = Field(
        default=None, description="What the student should try next."
    )
    assumptions: List[str] = Field(
        default_factory=list,
        description="Assumptions made during analysis.",
    )
    evidence_type: str = Field(
        default="external",
        pattern=r"^(source|external|inference|uncertain)$",
        description="Evidence classification for the feedback.",
    )


# ---------------------------------------------------------------------------
# Practice Session Contract
# ---------------------------------------------------------------------------


class PracticeSession(BaseModel):
    """A complete practice session for a student on a problem."""

    attempt: PracticeAttempt
    problem: PracticeProblem
    submissions: List[PracticeSubmission] = Field(default_factory=list)
    feedback_history: List[SubmissionFeedback] = Field(default_factory=list)
    hint_history: List[HintResponse] = Field(default_factory=list)
    is_complete: bool = Field(default=False, description="Whether the problem is solved.")
    final_result: Optional[str] = Field(
        default=None,
        pattern=r"^(correct|partially_correct|incorrect|incomplete|pending_execution)$",
    )
'''

# Read current programming.py content
with open('backend/app/tools/domains/programming.py', 'r') as f:
    programming_content = f.read()

# Append practice_contract.py content to programming.py
with open('backend/app/tools/domains/programming.py', 'a') as f:
    f.write('\n')
    f.write(practice_content)

print(f'Practice content appended. Total lines now: {len(open("backend/app/tools/domains/programming.py").readlines())}')