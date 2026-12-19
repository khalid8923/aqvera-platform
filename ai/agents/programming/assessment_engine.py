"""Programming Assessment & Question Bank Integration Engine.

Provides a reusable capability for AQVERA's Programming domain to manage
academic assessments, question banks, student attempts, evaluation, scoring,
and feedback.

Built on top of:
- TASK 04 - Academic Content Integration (context building)
- TASK 05 - Educational Explanation Engine (educational explanations)
- TASK 06 - Code Understanding & Debugging Engine (code analysis)
- Shared AQVERA Assessment Infrastructure (existing models and APIs)

Does NOT:
- Duplicate shared assessment infrastructure
- Execute student code
- Create a separate assessment engine
- Fabricate academic sources or questions
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.course import User, Course
from app.models.study import Assessment, AssessmentQuestion, AssessmentAttempt, AssessmentAnswer, Topic
from app.models.adaptive_learning import StudentConceptMastery
from app.services.student_context import build_student_context

from app.tools.domains.programming.practice_contract import (
    PracticeProblem,
    PracticeAttempt,
    PRACTICE_STATE_IN_PROGRESS,
    PRACTICE_STATE_COMPLETED,
    SUBMISSION_RESULT_CORRECT,
    SUBMISSION_RESULT_PARTIALLY_CORRECT,
    SUBMISSION_RESULT_INCORRECT,
    SUBMISSION_RESULT_INCOMPLETE,
    SUBMISSION_RESULT_PENDING_EXECUTION,
)
from app.tools.domains.programming.assessment_contract import (
    ProgrammingQuestion,
    ProgrammingAssessment,
    ProgrammingQuestionBank,
    ProgrammingAssessmentResult,
    ProgrammingEvaluationResult,
    ProgrammingQuestionReference,
    ProgrammingAssessmentReference,
    ProgrammingSourceReference,
    ProgrammingBibliographicRecord,
    ProgrammingEdition,
    ProgrammingSourcePage,
    ProgrammingSourceChunk,
    ProgrammingSourceEvidence,
    ProgrammingVerificationStatus,
    ProgrammingIngestionStatus,
    ProgrammingCourseSourceLink,
    VERIFIED,
    NEEDS_VERIFICATION,
    REJECTED,
    INGESTED,
    PARTIAL,
    NOT_INGESTED,
    mark_verified,
    registry_summary,
    domain_coverage,
    source_registry_summary,
    VERIFIED_SOURCES,
    NEEDS_VERIFICATION_SOURCES,
    REJECTED_SOURCES,
    INGESTED_SOURCES,
    PARTIAL_SOURCES,
    NOT_INGESTED_SOURCES,
    mark_source_verified,
    mark_source_needs_verification,
    mark_source_rejected,
    mark_source_ingested,
    mark_source_partial,
    mark_source_not_ingested,
)
from ai.agents.programming.context_builder import ProgrammingContextBuilder
from ai.agents.programming.code_understanding_engine import CodeUnderstandingEngine
from ai.agents.programming.explanation_engine import ProgrammingExplanationEngine
from ai.agents.programming.security import sanitize_for_context, validate_input_sizes


# ---------------------------------------------------------------------------
# Assessment Result
# ---------------------------------------------------------------------------


@dataclass
class AssessmentResult:
    """Result from an assessment operation."""

    success: bool
    error: Optional[str] = None
    attempt: Optional[PracticeAttempt] = None
    result: Optional[ProgrammingAssessmentResult] = None
    feedback: Optional[SubmissionFeedback] = None
    evaluation: Optional[ProgrammingEvaluationResult] = None
    message: Optional[str] = None

    @property
    def is_error(self) -> bool:
        return not self.success and self.error is not None


# ---------------------------------------------------------------------------
# Assessment Engine
# ---------------------------------------------------------------------------


class AssessmentEngine:
    """Coordinates programming assessment creation, delivery, evaluation,
    and feedback.

    Responsibilities:
    1. Create assessment blueprints from question banks
    2. Select questions based on blueprint criteria
    3. Manage student attempts and submissions
    4. Evaluate submissions using deterministic rules and AI assistance
    5. Calculate scores and provide feedback
    6. Integrate with existing shared assessment infrastructure

    Does NOT:
    - Execute student code
    - Create a separate assessment engine
    - Duplicate shared assessment infrastructure
    - Fabricate questions or answers
    """

    def __init__(
        self,
        db: Session,
        user: User,
        orchestrator,
        code_engine: Optional[CodeUnderstandingEngine] = None,
        explanation_engine: Optional[ProgrammingExplanationEngine] = None,
    ) -> None:
        self.db = db
        self.user = user
        self.orchestrator = orchestrator
        self.code_engine = code_engine
        self.explanation_engine = explanation_engine
        self.context_builder = ProgrammingContextBuilder(db, user)
        # In-memory question bank for active assessments
        # Maps question_id -> ProgrammingQuestion
        self._question_bank: Dict[str, ProgrammingQuestion] = {}
        # In-memory blueprint registry
        # Maps blueprint_id -> ProgrammingAssessment
        self._blueprints: Dict[str, ProgrammingAssessment] = {}
        # In-memory attempt registry
        # Maps attempt_id -> AssessmentAttempt ORM model
        self._active_attempts: Dict[int, AssessmentAttempt] = {}

    # ------------------------------------------------------------------
    # Question Bank Management
    # ------------------------------------------------------------------

    def register_question(self, question: ProgrammingQuestion) -> None:
        """Register a programming question in the question bank."""
        self._question_bank[question.id] = question

    def get_question(self, question_id: str) -> Optional[ProgrammingQuestion]:
        """Retrieve a question by ID."""
        return self._question_bank.get(question_id)

    def list_questions(
        self,
        domain_key: Optional[str] = None,
        track_key: Optional[str] = None,
        course_id: Optional[int] = None,
        lesson_id: Optional[int] = None,
        topic_id: Optional[int] = None,
        question_type: Optional[str] = None,
        difficulty_level: Optional[str] = None,
        is_published: Optional[bool] = None,
    ) -> List[ProgrammingQuestion]:
        """List questions matching the given criteria."""
        results = []
        for question in self._question_bank.values():
            if domain_key and question.domain_key != domain_key:
                continue
            if track_key and question.track_key != track_key:
                continue
            if course_id and question.course_id != course_id:
                continue
            if lesson_id and question.lesson_id != lesson_id:
                continue
            if topic_id and question.topic_id != topic_id:
                continue
            if question_type and question.question_type != question_type:
                continue
            if difficulty_level and question.difficulty_level != difficulty_level:
                continue
            if is_published is not None and question.is_published != is_published:
                continue
            results.append(question)
        return results

    # ------------------------------------------------------------------
    # Assessment Blueprint Management
    # ------------------------------------------------------------------

    def create_blueprint(self, blueprint: ProgrammingAssessment) -> ProgrammingAssessment:
        """Register an assessment blueprint."""
        self._blueprints[blueprint.blueprint_id] = blueprint
        return blueprint

    def get_blueprint(self, blueprint_id: str) -> Optional[ProgrammingAssessment]:
        """Retrieve an assessment blueprint by ID."""
        return self._blueprints.get(blueprint_id)

    def list_blueprints(self) -> List[ProgrammingAssessment]:
        """List all assessment blueprints."""
        return list(self._blueprints.values())

    # ------------------------------------------------------------------
    # Assessment Session Management
    # ------------------------------------------------------------------

    def start_assessment(
        self,
        blueprint_id: str,
        student_id: int,
    ) -> AssessmentResult:
        """Start a new assessment attempt for a student.

        Args:
            blueprint_id: ID of the assessment blueprint to use.
            student_id: ID of the student taking the assessment.

        Returns:
            AssessmentResult with the created attempt.
        """
        blueprint = self._blueprints.get(blueprint_id)
        if blueprint is None:
            return AssessmentResult(
                success=False,
                error=f"Blueprint {blueprint_id} not found.",
            )

        # Create assessment attempt record
        attempt_record = AssessmentAttempt(
            assessment_id=blueprint.id,
            user_id=student_id,
            score=None,
            is_complete=False,
        )
        self.db.add(attempt_record)
        self.db.flush()

        attempt = PracticeAttempt(
            attempt_id=attempt_record.id,
            problem_id=blueprint.id,
            student_id=student_id,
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

        return AssessmentResult(
            success=True,
            attempt=attempt,
            message="Assessment attempt started successfully.",
        )

    def submit_answer(
        self,
        attempt_id: int,
        question_id: str,
        answer_text: Optional[str] = None,
        code: Optional[str] = None,
        language: str = "python",
    ) -> AssessmentResult:
        """Submit an answer to a question within an attempt.

        Args:
            attempt_id: ID of the attempt.
            question_id: ID of the question being answered.
            answer_text: Text answer, if applicable.
            code: Code submission, if applicable.
            language: Programming language used, if applicable.

        Returns:
            AssessmentResult with evaluation feedback.
        """
        try:
            # Validate input
            if code:
                sanitized = sanitize_for_context(
                    question="",
                    code_snippet=code,
                    execution_output=None,
                )
                code = sanitized["code_snippet"] or code

            # Retrieve attempt
            attempt = self._get_attempt(attempt_id)
            if attempt is None:
                return AssessmentResult(
                    success=False,
                    error="Attempt not found.",
                )
            if attempt.is_complete:
                return AssessmentResult(
                    success=False,
                    error="Attempt is already complete.",
                )

            # Get question
            question = self.get_question(question_id)
            if question is None:
                return AssessmentResult(
                    success=False,
                    error="Question not found.",
                )

            # Build context for evaluation
            context_result = self.context_builder.build_context(
                question=answer_text or code or "",
                feature_id="PRG-01",
                mode="review",
                track_key=question.track_key,
                course_id=question.course_id,
                lesson_id=question.lesson_id,
                topic=question.topic_id,
                learning_objective=question.learning_objective,
                code_snippet=code,
                language=language,
            )

            if not context_result.is_valid:
                return AssessmentResult(
                    success=False,
                    error="; ".join(context_result.errors),
                )

            # Evaluate submission
            evaluation = self._evaluate_submission(
                question=question,
                answer_text=answer_text,
                code=code,
                language=language,
                context_result=context_result,
            )

            # Record submission
            submission_record = AssessmentAnswer(
                attempt_id=attempt_id,
                question_id=int(question.id.split("-")[1]),  # Extract numeric ID
                answer_text=answer_text,
                code=code,
                is_correct=(
                    evaluation.score >= 0.8
                    if evaluation.score is not None
                    else None
                ),
                points_earned=(
                    question.max_score * evaluation.score
                    if evaluation.score is not None
                    else None
                ),
                confidence=(
                    evaluation.confidence
                    if evaluation.confidence
                    else None
                ),
            )
            self.db.add(submission_record)
            self.db.flush()

            # Update attempt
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

            return AssessmentResult(
                success=True,
                evaluation=evaluation,
                feedback=SubmissionFeedback(
                    attempt_id=attempt_id,
                    submission_index=attempt_record.submission_count or 0,
                    result=evaluation.result,
                    feedback_text=evaluation.feedback_text,
                    confirmed_findings=evaluation.confirmed_findings,
                    potential_issues=evaluation.potential_issues,
                    suggested_fix=evaluation.suggested_fix,
                    corrected_code=evaluation.corrected_code,
                    code_executed=evaluation.code_executed,
                    execution_required=evaluation.execution_required,
                    learning_point=evaluation.learning_point,
                    next_step=evaluation.next_step,
                    assumptions=evaluation.assumptions,
                    evidence_type=evaluation.evidence_type,
                ),
            )
        except Exception as exc:
            return AssessmentResult(
                success=False,
                error=f"Failed to submit answer: {exc}",
            )

    # ------------------------------------------------------------------
    # Private Helpers
    # ------------------------------------------------------------------

    def _get_attempt(self, attempt_id: int) -> Optional[PracticeAttempt]:
        """Retrieve an attempt by ID."""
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

    def _evaluate_submission(
        self,
        question: ProgrammingQuestion,
        answer_text: Optional[str],
        code: Optional[str],
        language: str,
        context_result: Any,
    ) -> ProgrammingEvaluationResult:
        """Evaluate a student submission using deterministic rules and AI.

        For deterministic question types (multiple choice, true/false),
        evaluates based on answer correctness.
        For code questions, uses Code Understanding Engine.
        For short answers, uses AI-assisted evaluation.
        """
        from ai.agents.programming.context_builder import (
            ProgrammingAIContext as BuilderContext,
        )
        from ai.agents.programming.context_composition import compose_context

        # Convert Pydantic context to builder context
        builder_context = BuilderContext(
            domain_key=context_result.context.domain_key,
            track_key=context_result.context.track_key,
            course_id=context_result.context.course_id,
            lesson_id=context_result.context.lesson_id,
            topic=context_result.context.topic,
            learning_objective=context_result.context.learning_objective,
            student_level=context_result.context.student_level,
            question=context_result.context.question,
            code_snippet=context_result.context.code_snippet,
            execution_output=context_result.context.execution_output,
            feature_id=context_result.context.feature_id,
            mode=context_result.context.mode,
            language=language,
        )
        composed = compose_context(builder_context)

        # Determine evaluation strategy based on question type
        if question.question_type in (
            "multiple_choice",
            "true_false",
            "multiple_select",
        ):
            return self._evaluate_deterministic(
                question=question,
                answer_text=answer_text,
                code=code,
                language=language,
                context_result=context_result,
            )
        elif question.question_type in (
            "code_writing",
            "code_correction",
            "code_completion",
        ):
            return self._evaluate_code(
                question=question,
                code=code,
                language=language,
                context_result=context_result,
            )
        elif question.question_type in (
            "short_answer",
            "conceptual",
            "algorithm_analysis",
        ):
            return self._evaluate_ai_assisted(
                question=question,
                answer_text=answer_text,
                code=code,
                language=language,
                context_result=context_result,
            )
        else:
            return ProgrammingEvaluationResult(
                question_id=question.id,
                question_type=question.question_type,
                result=SUBMISSION_RESULT_INCOMPLETE,
                score=0.0,
                confidence="low",
                feedback="Unable to evaluate this question type automatically.",
                evaluation_method="none",
                sources=[],
            )

    def _evaluate_deterministic(
        self,
        question: ProgrammingQuestion,
        answer_text: Optional[str],
        code: Optional[str],
        language: str,
        context_result: Any,
    ) -> ProgrammingEvaluationResult:
        """Evaluate deterministic question types (multiple choice, true/false)."""
        # For now, return a placeholder evaluation
        # In a full implementation, this would compare the answer
        # against the correct answer stored in the question
        return ProgrammingEvaluationResult(
            question_id=question.id,
            question_type=question.question_type,
            result=SUBMISSION_RESULT_PENDING_EXECUTION,
            score=None,
            confidence="low",
            feedback="Deterministic evaluation not yet implemented for this question type.",
            evaluation_method="deterministic",
            sources=[],
        )

    def _evaluate_code(
        self,
        question: ProgrammingQuestion,
        code: Optional[str],
        language: str,
        context_result: Any,
    ) -> ProgrammingEvaluationResult:
        """Evaluate code submissions using Code Understanding Engine."""
        if self.code_engine is None or code is None:
            return ProgrammingEvaluationResult(
                question_id=question.id,
                question_type=question.question_type,
                result=SUBMISSION_RESULT_PENDING_EXECUTION,
                score=None,
                confidence="low",
                feedback="Code evaluation engine not available or no code submitted.",
                evaluation_method="code_analysis",
                sources=[],
                code_executed=False,
            )

        import asyncio

        analysis_result = asyncio.run(
            self.code_engine.analyze_code(
                code=code,
                language=language,
                analysis_intent="DEBUG_CODE",
                domain_key=context_result.context.domain_key,
                track_key=context_result.context.track_key,
                course_id=context_result.context.course_id,
                lesson_id=context_result.context.lesson_id,
                topic=context_result.context.topic,
                learning_objective=context_result.context.learning_objective,
                code_snippet=code,
                student_level=context_result.context.student_level,
                db_session=self.db,
                current_user=self.user,
            )
        )

        if not analysis_result.is_success:
            return ProgrammingEvaluationResult(
                question_id=question.id,
                question_type=question.question_type,
                result=SUBMISSION_RESULT_PENDING_EXECUTION,
                score=None,
                confidence="low",
                feedback=analysis_result.error or "Code analysis failed.",
                evaluation_method="code_analysis",
                sources=[],
                code_executed=False,
            )

        return ProgrammingEvaluationResult(
            question_id=question.id,
            question_type=question.question_type,
            result=SUBMISSION_RESULT_PENDING_EXECUTION,
            score=None,
            confidence="medium",
            feedback=analysis_result.response.analysis_summary
            if analysis_result.response
            else "Code analysis completed.",
            evaluation_method="code_analysis",
            sources=[],
            code_executed=False,
        )

    def _evaluate_ai_assisted(
        self,
        question: ProgrammingQuestion,
        answer_text: Optional[str],
        code: Optional[str],
        language: str,
        context_result: Any,
    ) -> ProgrammingEvaluationResult:
        """Evaluate short answer or conceptual questions using AI."""
        if self.explanation_engine is None:
            return ProgrammingEvaluationResult(
                question_id=question.id,
                question_type=question.question_type,
                result=SUBMISSION_RESULT_PENDING_EXECUTION,
                score=None,
                confidence="low",
                feedback="Explanation engine not available for AI-assisted evaluation.",
                evaluation_method="ai_assisted",
                sources=[],
            )

        import asyncio

        eval_result = asyncio.run(
            self.explanation_engine.explain(
                question=f"Evaluate this answer: {answer_text or code}",
                feature_id="PRG-01",
                mode="review",
                student_level=context_result.context.student_level,
                code_snippet=code,
                language=language,
                db_session=self.db,
                current_user=self.user,
            )
        )

        if not eval_result.is_success:
            return ProgrammingEvaluationResult(
                question_id=question.id,
                question_type=question.question_type,
                result=SUBMISSION_RESULT_PENDING_EXECUTION,
                score=None,
                confidence="low",
                feedback=eval_result.error or "AI evaluation failed.",
                evaluation_method="ai_assisted",
                sources=[],
            )

        return ProgrammingEvaluationResult(
            question_id=question.id,
            question_type=question.question_type,
            result=SUBMISSION_RESULT_PENDING_EXECUTION,
            score=None,
            confidence="medium",
            feedback=eval_result.response.main_explanation
            if eval_result.response
            else "AI evaluation completed.",
            evaluation_method="ai_assisted",
            sources=[],
        )


def create_assessment_engine(
    db: Session,
    user: User,
    orchestrator=None,
    code_engine: Optional[CodeUnderstandingEngine] = None,
    explanation_engine: Optional[ProgrammingExplanationEngine] = None,
) -> AssessmentEngine:
    """Factory function to create an AssessmentEngine instance.

    Args:
        db: SQLAlchemy database session.
        user: Current authenticated user.
        orchestrator: Shared AI orchestrator instance (optional).
        code_engine: Optional CodeUnderstandingEngine for code analysis.
        explanation_engine: Optional ProgrammingExplanationEngine for explanations.

    Returns:
        A configured AssessmentEngine instance.
    """
    return AssessmentEngine(
        db=db,
        user=user,
        orchestrator=orchestrator,
        code_engine=code_engine,
        explanation_engine=explanation_engine,
    )