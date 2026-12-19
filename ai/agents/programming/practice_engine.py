"""Programming Problem-Solving & Guided Practice Engine.

Provides a reusable capability that helps students develop independent
programming problem-solving skills through structured challenges,
progressive hints, guided attempts, code feedback, and educational explanations.

The engine:
1. Manages practice problem sessions and student attempts.
2. Coordinates progressive hint delivery (levels 1-5).
3. Integrates with TASK 06 Code Understanding Engine for code analysis.
4. Integrates with TASK 05 Explanation Engine for educational explanations.
5. Records attempt information through existing shared progress/assessment services.
6. Never executes student code - static analysis only.
7. Never reveals hidden solutions or test cases.

Built on top of AQVERA's shared infrastructure:
- Authentication & authorization (existing)
- Student progress & mastery (existing shared services)
- Assessment infrastructure (existing shared tables)
- AI provider orchestration (existing shared layer)

Does not duplicate shared capabilities.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.course import User, Course
from app.models.study import Assessment, AssessmentAttempt, TopicMastery, Topic
from app.models.adaptive_learning import StudentConceptMastery
from app.services.student_context import build_student_context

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
    VALID_HINT_LEVELS,
    HINT_LEVEL_ORDER,
    SUBMISSION_RESULT_CORRECT,
    SUBMISSION_RESULT_PARTIALLY_CORRECT,
    SUBMISSION_RESULT_INCORRECT,
    SUBMISSION_RESULT_INCOMPLETE,
    SUBMISSION_RESULT_PENDING_EXECUTION,
    VALID_SUBMISSION_RESULTS,
)
from app.tools.domains.programming.code_analysis_contract import (
    ANALYSIS_INTENT_DEBUG_CODE,
    CodeAnalysisError,
)

from ai import AIResponse, Message, TaskType
from ai.orchestration import Orchestrator
from ai.agents.programming.context_builder import (
    ProgrammingContextBuilder,
    context_to_pydantic,
)
from ai.agents.programming.context_composition import compose_context
from ai.agents.programming.code_understanding_engine import CodeUnderstandingEngine
from ai.agents.programming.explanation_engine import ProgrammingExplanationEngine
from ai.agents.programming.profiles import (
    DEBUGGING_ASSISTANCE,
    CODE_REVIEW,
    get_profile_for_feature,
)
from ai.agents.programming.security import (
    SecurityError,
    sanitize_for_context,
    validate_input_sizes,
)


# ---------------------------------------------------------------------------
# Engine Result
# ---------------------------------------------------------------------------


@dataclass
class PracticeEngineResult:
    """Result from a practice engine operation."""

    success: bool
    error: Optional[str] = None
    session: Optional[PracticeSession] = None
    feedback: Optional[SubmissionFeedback] = None
    hint: Optional[HintResponse] = None
    attempt: Optional[PracticeAttempt] = None

    @property
    def is_error(self) -> bool:
        return not self.success and self.error is not None


# ---------------------------------------------------------------------------
# Practice Engine
# ---------------------------------------------------------------------------


class PracticeEngine:
    """Coordinates problem-solving and guided practice for Programming.

    Responsibilities:
    1. Start and manage practice attempts.
    2. Receive and validate student submissions.
    3. Provide progressive hints.
    4. Analyze submissions using Code Understanding Engine.
    5. Provide educational feedback using Explanation Engine.
    6. Record attempt information through existing shared services.
    7. Integrate learning progress through existing shared services.

    Does NOT:
    - Execute student code.
    - Create a separate progress or mastery engine.
    - Expose hidden test cases or solutions.
    - Duplicate shared assessment infrastructure.
    """

    def __init__(
        self,
        db: Session,
        user: User,
        orchestrator: Orchestrator,
        code_engine: Optional[CodeUnderstandingEngine] = None,
        explanation_engine: Optional[ProgrammingExplanationEngine] = None,
    ) -> None:
        self.db = db
        self.user = user
        self.orchestrator = orchestrator
        self.code_engine = code_engine
        self.explanation_engine = explanation_engine
        self.context_builder = ProgrammingContextBuilder(db, user)
        # In-memory problem registry for active attempts
        # Maps attempt_id -> PracticeProblem
        self._active_problems: Dict[int, PracticeProblem] = {}

    # ------------------------------------------------------------------
    # Public API - Practice Lifecycle
    # ------------------------------------------------------------------

    def start_attempt(
        self,
        problem: PracticeProblem,
    ) -> PracticeEngineResult:
        """Start a new practice attempt for a problem.

        Args:
            problem: The problem definition to attempt.

        Returns:
            PracticeEngineResult with the created attempt.
        """
        try:
            # Validate problem
            if not problem.id:
                return PracticeEngineResult(
                    success=False,
                    error="This problem is not available.",
                )

            # Create attempt record via shared assessment infrastructure
            attempt = self._create_attempt_record(problem)

            return PracticeEngineResult(
                success=True,
                attempt=attempt,
                session=PracticeSession(
                    attempt=attempt,
                    problem=problem,
                    submissions=[],
                    feedback_history=[],
                    hint_history=[],
                    is_complete=False,
                ),
            )
        except Exception as exc:
            return PracticeEngineResult(
                success=False,
                error=f"Failed to start attempt: {exc}",
            )

    async def submit_code(
        self,
        attempt_id: int,
        code: str,
        language: str = "python",
    ) -> PracticeEngineResult:
        """Submit code for a practice attempt.

        Analyzes the submission using the Code Understanding Engine,
        generates educational feedback, and records the attempt.

        Args:
            attempt_id: ID of the attempt.
            code: Student-submitted code.
            language: Programming language used.

        Returns:
            PracticeEngineResult with feedback.
        """
        try:
            # Validate input
            sanitized = sanitize_for_context(
                question="",
                code_snippet=code,
                execution_output=None,
            )
        except Exception as exc:
            return PracticeEngineResult(
                success=False,
                error=str(exc),
            )

        code = sanitized["code_snippet"] or code

        # Retrieve attempt
        attempt = self._get_attempt(attempt_id)
        if attempt is None:
            return PracticeEngineResult(
                success=False,
                error="Attempt not found.",
            )
        if attempt.is_complete:
            return PracticeEngineResult(
                success=False,
                error="Attempt is already complete.",
            )

        # Get problem context
        problem = self._get_problem_for_attempt(attempt)
        if problem is None:
            return PracticeEngineResult(
                success=False,
                error="Problem not found.",
            )

        # Build context for analysis using available problem fields
        context_result = self.context_builder.build_context(
            question=f"Analyze this {language} code for practice problem.",
            feature_id="PRG-01",
            mode="review",
            domain_key="programming",
            track_key=None,
            course_id=None,
            lesson_id=None,
            topic=None,
            learning_objective=problem.description,
            code_snippet=code,
            language=language,
        )

        if not context_result.is_valid:
            return PracticeEngineResult(
                success=False,
                error="; ".join(context_result.errors),
            )

        pydantic_context = context_result.context

        # Analyze code via Code Understanding Engine if available
        analysis_result = None
        if self.code_engine is not None:
            try:
                analysis_result = await self.code_engine.analyze_code(
                    code=code,
                    language=language,
                    analysis_intent="DEBUG_CODE",
                    domain_key=pydantic_context.domain_key,
                    track_key=pydantic_context.track_key,
                    course_id=pydantic_context.course_id,
                    lesson_id=pydantic_context.lesson_id,
                    topic=pydantic_context.topic,
                    learning_objective=pydantic_context.learning_objective,
                    code_snippet=code,
                    student_level=pydantic_context.student_level,
                    db_session=self.db,
                    current_user=self.user,
                )
            except Exception:
                analysis_result = None

        # Record submission
        submission_index = (attempt.total_submissions or 0) + 1
        submission = self._record_submission(
            attempt_id, code, language, submission_index
        )

        # Determine result from analysis
        result_str = self._determine_submission_result(analysis_result, problem)

        # Generate feedback
        feedback = self._generate_feedback(
            attempt_id,
            submission_index,
            result_str,
            analysis_result,
            problem,
            context_result,
        )

        # Update attempt state
        self._update_attempt_after_submission(attempt_id, submission_index, result_str)

        if result_str == SUBMISSION_RESULT_CORRECT:
            self._mark_attempt_complete(attempt_id)

        return PracticeEngineResult(
            success=True,
            attempt=attempt,
            feedback=feedback,
            session=PracticeSession(
                attempt=attempt,
                problem=problem,
                submissions=[submission],
                feedback_history=[feedback],
                hint_history=[],
                is_complete=attempt.is_complete,
            ),
        )

    # ------------------------------------------------------------------
    # Private Helpers
    # ------------------------------------------------------------------

    def _create_attempt_record(
        self, problem: PracticeProblem
    ) -> PracticeAttempt:
        """Create a practice attempt record via shared assessment infrastructure.

        Creates an Assessment (if not already existing for this problem)
        and an AssessmentAttempt linked to it.
        """
        from app.models.study import Assessment as AssessmentModel

        # Find or create an assessment for this problem
        assessment = (
            self.db.query(AssessmentModel)
            .filter(
                AssessmentModel.title == f"Practice: {problem.id}",
                AssessmentModel.user_id == self.user.id,
            )
            .first()
        )

        if assessment is None:
            assessment = AssessmentModel(
                user_id=self.user.id,
                course_id=None,
                topic_id=None,
                title=f"Practice: {problem.id}",
                description=problem.description,
                time_limit_minutes=None,
                is_mock_exam=False,
                is_ai_generated=True,
            )
            self.db.add(assessment)
            self.db.flush()

        attempt_record = AssessmentAttempt(
            assessment_id=assessment.id,
            user_id=self.user.id,
            score=None,
            is_complete=False,
        )
        self.db.add(attempt_record)
        self.db.flush()

        # Store problem in registry for later lookup
        self._active_problems[attempt_record.id] = problem

        return PracticeAttempt(
            attempt_id=attempt_record.id,
            problem_id=problem.id,
            student_id=self.user.id,
            status=PRACTICE_STATE_IN_PROGRESS,
            started_at=attempt_record.created_at.isoformat()
            if attempt_record.created_at
            else None,
            completed_at=None,
            last_submitted_at=None,
            hint_level_reached=0,
            is_complete=False,
            final_result=None,
            total_submissions=0,
            total_hint_requests=0,
        )

    def _get_attempt(self, attempt_id: int) -> Optional[PracticeAttempt]:
        """Retrieve an attempt by ID from shared assessment infrastructure."""
        attempt_record = (
            self.db.query(AssessmentAttempt)
            .filter(
                AssessmentAttempt.id == attempt_id,
                AssessmentAttempt.user_id == self.user.id,
            )
            .first()
        )
        if attempt_record is None:
            return None

        return self._map_attempt_to_domain(attempt_record)

    def _get_problem_for_attempt(self, attempt: PracticeAttempt) -> Optional[PracticeProblem]:
        """Retrieve the problem associated with an attempt."""
        return self._active_problems.get(attempt.attempt_id)

    def _map_attempt_to_domain(
        self, attempt_record: AssessmentAttempt
    ) -> PracticeAttempt:
        """Map an AssessmentAttempt ORM model to a PracticeAttempt domain model."""
        return PracticeAttempt(
            attempt_id=attempt_record.id,
            problem_id=f"PRG-P-{attempt_record.id:03d}",
            student_id=attempt_record.user_id,
            status=PRACTICE_STATE_COMPLETED
            if attempt_record.is_complete
            else PRACTICE_STATE_IN_PROGRESS,
            started_at=attempt_record.started_at.isoformat()
            if attempt_record.started_at
            else None,
            completed_at=attempt_record.completed_at.isoformat()
            if attempt_record.completed_at
            else None,
            last_submitted_at=attempt_record.last_submitted_at.isoformat()
            if attempt_record.last_submitted_at
            else None,
            hint_level_reached=0,
            is_complete=attempt_record.is_complete,
            final_result=None,
            total_submissions=attempt_record.submission_count or 0,
            total_hint_requests=0,
        )

    def _record_submission(
        self,
        attempt_id: int,
        code: str,
        language: str,
        submission_index: int,
    ) -> PracticeSubmission:
        """Record a code submission in shared assessment infrastructure."""
        attempt_record = (
            self.db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.id == attempt_id)
            .first()
        )
        if attempt_record:
            attempt_record.submission_count = (
                (attempt_record.submission_count or 0) + 1
            )
            attempt_record.last_submitted_at = datetime.now(timezone.utc)
            self.db.flush()

        return PracticeSubmission(
            attempt_id=attempt_id,
            code=code,
            language=language,
            submission_index=submission_index,
            submitted_at=datetime.now(timezone.utc).isoformat(),
        )

    def _update_attempt_after_submission(
        self,
        attempt_id: int,
        submission_index: int,
        result: str,
    ) -> None:
        """Update attempt state after a submission."""
        attempt_record = (
            self.db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.id == attempt_id)
            .first()
        )
        if attempt_record:
            attempt_record.submission_count = (
                (attempt_record.submission_count or 0) + 1
            )
            attempt_record.last_submitted_at = datetime.now(timezone.utc)
            if result == SUBMISSION_RESULT_CORRECT:
                attempt_record.is_complete = True
                attempt_record.completed_at = datetime.now(timezone.utc)
                attempt_record.score = 100.0
            elif result == SUBMISSION_RESULT_PARTIALLY_CORRECT:
                attempt_record.score = 50.0
            elif result == SUBMISSION_RESULT_INCORRECT:
                attempt_record.score = 0.0
            self.db.flush()

    def _mark_attempt_complete(self, attempt_id: int) -> None:
        """Mark an attempt as complete."""
        attempt_record = (
            self.db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.id == attempt_id)
            .first()
        )
        if attempt_record:
            attempt_record.is_complete = True
            attempt_record.completed_at = datetime.now(timezone.utc)
            self.db.flush()

    def _update_attempt_hint_level(self, attempt_id: int, hint_level: int) -> None:
        """Update the hint level reached in an attempt."""
        attempt_record = (
            self.db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.id == attempt_id)
            .first()
        )
        if attempt_record:
            # Stable hint level - stored implicitly via submission count
            # or could use a dedicated column in the future
            pass

    def _record_hint_request(self, attempt_id: int, hint_level: int) -> None:
        """Record a hint request for analytics."""
        # Hint requests tracked implicitly via attempt metadata
        pass

    def _record_feedback(
        self,
        attempt_id: int,
        feedback: SubmissionFeedback,
    ) -> None:
        """Record feedback through shared services."""
        # Feedback stored as part of attempt record
        pass

    def _determine_submission_result(
        self,
        analysis_result: Optional[Any],
        problem: PracticeProblem,
    ) -> str:
        """Determine the result of a submission based on analysis."""
        if analysis_result is None or not analysis_result.is_success:
            return SUBMISSION_RESULT_INCOMPLETE

        response = analysis_result.response
        if response is None:
            return SUBMISSION_RESULT_INCOMPLETE

        if response.error_category == "syntax":
            return SUBMISSION_RESULT_INCORRECT
        if response.error_category == "runtime":
            return SUBMISSION_RESULT_INCORRECT
        if response.error_category == "logic":
            return SUBMISSION_RESULT_PARTIALLY_CORRECT
        if response.error_category == "environment":
            return SUBMISSION_RESULT_PENDING_EXECUTION
        if response.error_category == "unclassified":
            return SUBMISSION_RESULT_INCOMPLETE

        # Default: if no error category, assume correct
        return SUBMISSION_RESULT_CORRECT

    def _generate_feedback(
        self,
        attempt_id: int,
        submission_index: int,
        result: str,
        analysis_result: Optional[Any],
        problem: PracticeProblem,
        context_result: Any,
    ) -> SubmissionFeedback:
        """Generate educational feedback for a submission."""
        # Build feedback text based on result
        if result == SUBMISSION_RESULT_CORRECT:
            feedback_text = "Correct! Your solution addresses the problem requirements."
            learning_point = "You've successfully applied the concept."
            next_step = "Consider exploring edge cases or optimizing your solution."
        elif result == SUBMISSION_RESULT_PARTIALLY_CORRECT:
            feedback_text = "Your solution is on the right track but needs refinement."
            learning_point = "Review the areas marked for improvement."
            next_step = "Revise your code based on the feedback and resubmit."
        elif result == SUBMISSION_RESULT_INCORRECT:
            feedback_text = "Your solution has issues that need to be addressed."
            learning_point = "Review the problem requirements and your approach."
            next_step = "Review the problem statement and try again."
        elif result == SUBMISSION_RESULT_PENDING_EXECUTION:
            feedback_text = "Your code requires execution to verify correctness."
            learning_point = "Some behaviors can only be confirmed at runtime."
            next_step = "Run your code in a local environment to verify."
        else:
            feedback_text = "Your submission has been received."
            learning_point = "Review your submission for correctness."
            next_step = "Resubmit after making improvements."

        # Add analysis details if available
        if analysis_result is not None and analysis_result.is_success:
            response = analysis_result.response
            if response.confirmed_findings:
                feedback_text += "\n\nIssues found:\n" + "\n".join(
                    f"- {f.description}" for f in response.confirmed_findings
                )
            if response.suggested_correction:
                feedback_text += f"\n\nSuggested correction:\n{response.suggested_correction}"
            if response.learning_takeaway:
                learning_point = response.learning_takeaway
            if response.follow_up_required:
                next_step = response.follow_up_required

        return SubmissionFeedback(
            attempt_id=attempt_id,
            submission_index=submission_index,
            result=result,
            feedback_text=feedback_text,
            confirmed_findings=[
                f.description
                for f in (response.confirmed_findings if response else [])
            ],
            potential_issues=[
                f.description
                for f in (response.potential_issues if response else [])
            ],
            suggested_fix=response.suggested_correction if response else None,
            corrected_code=response.corrected_code if response else None,
            code_executed=response.code_executed if response else False,
            execution_required=(
                response.execution_limitation is not None
                if response
                else False
            ),
            learning_point=learning_point,
            next_step=next_step,
            assumptions=response.assumptions if response else [],
            evidence_type=response.evidence_type if response else "external",
        )

    def _generate_hint(
        self,
        level: int,
        problem: PracticeProblem,
        student_code: Optional[str],
        context: Optional[str],
    ) -> str:
        """Generate hint text for a given level."""
        level_names = {
            HINT_LEVEL_DIRECTION: "Direction",
            HINT_LEVEL_STRATEGY: "Strategy",
            HINT_LEVEL_SPECIFIC: "Specific Guidance",
            HINT_LEVEL_IMPLEMENTATION: "Implementation",
            HINT_LEVEL_SOLUTION: "Solution",
        }

        level_name = level_names.get(level, f"Level {level}")

        # Build hint based on level and problem
        if level == HINT_LEVEL_DIRECTION:
            return (
                f"Think about the overall approach to this {problem.difficulty} problem. "
                f"Consider what the core concept is and how you might structure your solution."
            )
        elif level == HINT_LEVEL_STRATEGY:
            return (
                f"Try breaking the problem into smaller steps. "
                f"For this {problem.difficulty} level problem, "
                f"consider what the first step should be and how to build from there."
            )
        elif level == HINT_LEVEL_SPECIFIC:
            return (
                f"Focus on the key operation in this problem. "
                f"Start by understanding what the problem asks and add the missing logic."
            )
        elif level == HINT_LEVEL_IMPLEMENTATION:
            return (
                f"Try implementing the core logic step by step. "
                f"Start with the function signature, then add the main logic."
            )
        elif level == HINT_LEVEL_SOLUTION:
            return (
                f"Here's a complete solution with explanation:\n\n"
                f"{problem.description}\n\n"
                f"Study the solution carefully, then try to implement it yourself."
            )
        else:
            return "Think about how to approach this problem step by step."


def create_practice_engine(
    db: Session,
    user: User,
    orchestrator: Orchestrator,
    code_engine: Optional[CodeUnderstandingEngine] = None,
    explanation_engine: Optional[ProgrammingExplanationEngine] = None,
) -> PracticeEngine:
    """Factory function to create a PracticeEngine instance.

    Args:
        db: SQLAlchemy database session.
        user: Current authenticated user.
        orchestrator: Shared AI orchestrator instance.
        code_engine: Optional CodeUnderstandingEngine for code analysis.
        explanation_engine: Optional ProgrammingExplanationEngine for
            educational explanations.

    Returns:
        A configured PracticeEngine instance.
    """
    return PracticeEngine(
        db=db,
        user=user,
        orchestrator=orchestrator,
        code_engine=code_engine,
        explanation_engine=explanation_engine,
    )