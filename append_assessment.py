"""Programming Assessment Contract.

Defines structured Pydantic models for Programming question banks,
assessment blueprints, student attempts, evaluation results, and feedback.

These contracts integrate with AQVERA's shared assessment infrastructure
(backend/app/models/study.py: Assessment, AssessmentQuestion, AssessmentAttempt,
AssessmentAnswer) without duplicating it.

The Programming module owns:
- Question metadata and domain classification
- Question type definitions specific to Programming
- Assessment blueprints and templates
- Programming-specific evaluation rubrics
- Programming feedback strategies

Shared Core owns:
- Generic assessment lifecycle
- Student attempt infrastructure
- Generic scoring and result persistence
- Generic question delivery
- Generic authorization
- Assessment history
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any


# ---------------------------------------------------------------------------
# Question Types
# ---------------------------------------------------------------------------

QUESTION_TYPE_MULTIPLE_CHOICE = "multiple_choice"
QUESTION_TYPE_MULTIPLE_SELECT = "multiple_select"
QUESTION_TYPE_TRUE_FALSE = "true_false"
QUESTION_TYPE_SHORT_ANSWER = "short_answer"
QUESTION_TYPE_CODE_COMPLETION = "code_completion"
QUESTION_TYPE_CODE_WRITING = "code_writing"
QUESTION_TYPE_CODE_CORRECTION = "code_correction"
QUESTION_TYPE_OUTPUT_PREDICTION = "output_prediction"
QUESTION_TYPE_FIND_ERROR = "find_error"
QUESTION_TYPE_ALGORITHM_ANALYSIS = "algorithm_analysis"
QUESTION_TYPE_CODE_TRACE = "code_trace"
QUESTION_TYPE_CONCEPTUAL = "conceptual"

VALID_QUESTION_TYPES = {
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
}

# ---------------------------------------------------------------------------
# Question Difficulty Levels
# ---------------------------------------------------------------------------

QUESTION_DIFFICULTY_BEGINNER = "beginner"
QUESTION_DIFFICULTY_INTERMEDIATE = "intermediate"
QUESTION_DIFFICULTY_ADVANCED = "advanced"

VALID_DIFFICULTY_LEVELS = {
    QUESTION_DIFFICULTY_BEGINNER,
    QUESTION_DIFFICULTY_INTERMEDIATE,
    QUESTION_DIFFICULTY_ADVANCED,
}

# ---------------------------------------------------------------------------
# Assessment Statuses
# ---------------------------------------------------------------------------

ASSESSMENT_STATUS_DRAFT = "draft"
ASSESSMENT_STATUS_PUBLISHED = "published"
ASSESSMENT_STATUS_ARCHIVED = "archived"

VALID_ASSESSMENT_STATUSES = {
    ASSESSMENT_STATUS_DRAFT,
    ASSESSMENT_STATUS_PUBLISHED,
    ASSESSMENT_STATUS_ARCHIVED,
}

# ---------------------------------------------------------------------------
# Attempt Statuses
# ---------------------------------------------------------------------------

ATTEMPT_STATUS_NOT_STARTED = "not_started"
ATTEMPT_STATUS_IN_PROGRESS = "in_progress"
ATTEMPT_STATUS_SUBMITTED = "submitted"
ATTEMPT_STATUS_EVALUATED = "evaluated"
ATTEMPT_STATUS_COMPLETED = "completed"

VALID_ATTEMPT_STATUSES = {
    ATTEMPT_STATUS_NOT_STARTED,
    ATTEMPT_STATUS_IN_PROGRESS,
    ATTEMPT_STATUS_SUBMITTED,
    ATTEMPT_STATUS_EVALUATED,
    ATTEMPT_STATUS_COMPLETED,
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
# Error Categories
# ---------------------------------------------------------------------------

ERROR_CATEGORY_SYNTAX = "syntax"
ERROR_CATEGORY_RUNTIME = "runtime"
ERROR_CATEGORY_LOGIC = "logic"
ERROR_CATEGORY_ENVIRONMENT = "environment"
ERROR_CATEGORY_UNCLASSIFIED = "unclassified"

VALID_ERROR_CATEGORIES = {
    ERROR_CATEGORY_SYNTAX,
    ERROR_CATEGORY_RUNTIME,
    ERROR_CATEGORY_LOGIC,
    ERROR_CATEGORY_ENVIRONMENT,
    ERROR_CATEGORY_UNCLASSIFIED,
}


# ---------------------------------------------------------------------------
# Programming Question Contract
# ---------------------------------------------------------------------------


class ProgrammingQuestion(BaseModel):
    """A programming question definition.

    Represents a single assessment question within AQVERA's Programming
    domain. All fields except question_id and title are optional to allow
    partial question definitions.
    """

    question_id: str = Field(
        ...,
        pattern=r"^PRG-Q-\d{4}$",
        description="Stable question identifier (e.g., PRG-Q-0001).",
    )
    title: str = Field(..., min_length=1, description="Human-readable question title.")
    description: str = Field(
        ...,
        min_length=1,
        description="Full question statement describing what to answer or build.",
    )
    question_type: str = Field(
        default=QUESTION_TYPE_MULTIPLE_CHOICE,
        pattern=r"^(multiple_choice|multiple_select|true_false|short_answer|code_completion|code_writing|code_correction|output_prediction|find_error|algorithm_analysis|code_trace|conceptual)$",
        description="Type of programming question.",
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
    max_score: float = Field(
        default=1.0,
        ge=0.0,
        le=100.0,
        description="Maximum score for this question.",
    )
    is_published: bool = Field(
        default=False,
        description="Whether this question is visible to students.",
    )
    is_archived: bool = Field(
        default=False,
        description="Whether this question is archived.",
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

    @field_validator("question_id")
    @classmethod
    def _validate_question_id(cls, v: str) -> str:
        import re

        if not re.fullmatch(r"PRG-Q-\d{4}", v):
            raise ValueError(
                f"Invalid question ID '{v}'. Expected format PRG-Q-NNNN (e.g., PRG-Q-0001)."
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

    @field_validator("question_type")
    @classmethod
    def _validate_question_type(cls, v: str) -> str:
        if v not in VALID_QUESTION_TYPES:
            raise ValueError(f"Invalid question type '{v}'.")
        return v
'''

with open('backend/app/tools/domains/programming.py', 'a') as f:
    f.write('\n')
    f.write(content)

print('Assessment contract appended successfully')
print(f'Total lines now: {len(open("backend/app/tools/domains/programming.py").readlines())}')
'''

# Actually I should just run this directly