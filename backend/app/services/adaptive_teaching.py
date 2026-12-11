"""Adaptive teaching loop service.

Implements the Understand → Teach → Test → Diagnose → Adapt → Track cycle.
All mastery updates flow through the existing evidence-based assessment path
(update_mastery_from_attempt). The AI never assigns mastery directly.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from app.models.course import User, Course, Lesson
from app.models.student import (
    AdaptiveSession,
    AdaptiveSessionPhase,
    AdaptiveIssueType,
    ComprehensionQuestion,
    DiagnosisResult,
)
from app.models.study import (
    Assessment,
    AssessmentAttempt,
    AssessmentAnswer,
    AssessmentQuestion,
    Topic,
    TopicMastery,
)
from app.schemas.student import (
    AdaptiveSessionRead,
    AdaptiveSessionCreate,
    ComprehensionQuestionRead,
    DiagnosisResultRead,
    AdaptiveStartRequest,
    AdaptiveStartResponse,
    AdaptiveQuestionResponse,
    AdaptiveAnswerSubmit,
    AdaptiveDiagnosisResponse,
    AdaptiveSessionStatus,
)
from app.services import adaptive as adaptive_service
from app.services.student_context import build_student_context


def _now() -> datetime:
    return datetime.now(timezone.utc)


def get_or_create_session(
    db: Session,
    user: User,
    course_id: int,
    lesson_id: Optional[int] = None,
    topic_id: Optional[int] = None,
) -> AdaptiveSession:
    """Get an active incomplete adaptive session for this user/course/lesson,
    or create a new one."""
    session = (
        db.query(AdaptiveSession)
        .filter(
            AdaptiveSession.user_id == user.id,
            AdaptiveSession.course_id == course_id,
            AdaptiveSession.completed.is_(False),
        )
        .order_by(AdaptiveSession.created_at.desc())
        .first()
    )
    if session is not None:
        return session

    session = AdaptiveSession(
        user_id=user.id,
        course_id=course_id,
        lesson_id=lesson_id,
        topic_id=topic_id,
        current_phase=AdaptiveSessionPhase.UNDERSTAND,
        adaptation_count=0,
        completed=False,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def start_adaptive_session(
    db: Session,
    user: User,
    request: AdaptiveStartRequest,
) -> AdaptiveStartResponse:
    """Start a new adaptive teaching session."""
    session = get_or_create_session(db, user, request.course_id, request.lesson_id, request.topic_id)

    course = (
        db.query(Course).filter(Course.id == request.course_id, Course.owner_id == user.id).first()
    )
    if course is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Course not found")

    lesson = None
    if request.lesson_id:
        lesson = (
            db.query(Lesson).filter(Lesson.id == request.lesson_id).first()
        )

    topic = None
    if request.topic_id:
        topic = db.query(Topic).filter(Topic.id == request.topic_id).first()

    context_parts = [f"Starting adaptive learning for course: {course.title}"]
    if lesson:
        context_parts.append(f"Lesson: {lesson.title}")
    if topic:
        context_parts.append(f"Topic: {topic.title}")

    mode = request.mode
    if mode == "pro_max":
        # Validate Pro Max against the existing eligible-model system. Pro Max
        # never silently falls back to a paid provider or pretends to be active
        # when no eligible model exists.
        from app.services.ai_runtime import get_runtime, pro_max_chat_model

        runtime = get_runtime()
        pro_max_model = pro_max_chat_model(runtime)
        if pro_max_model is None:
            from fastapi import HTTPException, status

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Pro Max is unavailable: no eligible model is registered and "
                    "active for advanced tutoring. Standard mode remains available."
                ),
            )

    session = AdaptiveSession(
        user_id=user.id,
        course_id=request.course_id,
        lesson_id=lesson.id if lesson else None,
        topic_id=topic.id if topic else None,
        current_phase=AdaptiveSessionPhase.UNDERSTAND,
        adaptation_count=0,
        max_adaptations=3,
        completed=False,
        mode=mode,
        session_data={"mode": mode},
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    context_parts = [f"Starting adaptive learning for course: {course.title}"]
    if lesson:
        context_parts.append(f"Lesson: {lesson.title}")
    if topic:
        context_parts.append(f"Topic: {topic.title}")
    context_parts.append(f"Mode: {mode}.")

    return AdaptiveStartResponse(
        session_id=session.id,
        phase=session.current_phase,
        mode=mode,
        message=". ".join(context_parts) + " The adaptive loop will guide you through understand, teach, test, diagnose, adapt, and track.",
    )


def get_adaptive_session(
    db: Session, user: User, session_id: int
) -> Optional[AdaptiveSession]:
    """Get an adaptive session owned by the user."""
    return (
        db.query(AdaptiveSession)
        .filter(AdaptiveSession.id == session_id, AdaptiveSession.user_id == user.id)
        .first()
    )


def _determine_issue_type(
    is_correct: Optional[bool],
    is_partial: bool,
    answer_text: Optional[str],
    question: Optional[ComprehensionQuestion],
) -> str:
    """Determine the issue type from a student's answer using deterministic rules."""
    if is_correct is True:
        return AdaptiveIssueType.CORRECT_UNDERSTANDING
    if is_partial:
        return AdaptiveIssueType.PARTIAL_UNDERSTANDING
    if is_correct is False:
        # Heuristic classification based on question type and answer characteristics
        if question and question.question_type == "numerical":
            return AdaptiveIssueType.CALCULATION_MISTAKE
        if question and question.question_type == "multiple_choice":
            return AdaptiveIssueType.INCORRECT_PROCEDURE
        # Short answer incorrect -> could be conceptual or procedural
        return AdaptiveIssueType.CONCEPTUAL_MISUNDERSTANDING
    return AdaptiveIssueType.CONCEPTUAL_MISUNDERSTANDING


def _recommended_action_for_issue(issue_type: str) -> str:
    """Map a diagnosed issue type to a teaching action."""
    mapping = {
        AdaptiveIssueType.CONCEPTUAL_MISUNDERSTANDING: (
            "Provide a simpler explanation with an analogy, then re-check understanding."
        ),
        AdaptiveIssueType.INCORRECT_FORMULA: (
            "Break down the formula, show each variable, and provide a worked example."
        ),
        AdaptiveIssueType.INCORRECT_PROCEDURE: (
            "Walk through the correct procedure step by step, then offer a similar problem."
        ),
        AdaptiveIssueType.CALCULATION_MISTAKE: (
            "Show the step-by-step numerical solution, highlighting where the calculation went wrong."
        ),
        AdaptiveIssueType.MISSING_PREREQUISITE: (
            "Briefly review the prerequisite knowledge, then return to the current topic."
        ),
        AdaptiveIssueType.PARTIAL_UNDERSTANDING: (
            "Clarify only the missing part, then offer a targeted follow-up question."
        ),
        AdaptiveIssueType.CORRECT_UNDERSTANDING: (
            "Reinforce the concept and offer a slightly harder question to deepen mastery."
        ),
    }
    return mapping.get(issue_type, "Review the concept and try again.")


# --- Answer evaluation (deterministic, evidence-grounded) ---

NUMERIC_ABSOLUTE_TOLERANCE = 0.01
NUMERIC_RELATIVE_TOLERANCE = 0.01  # 1% relative tolerance

RUBRIC_CORRECT_THRESHOLD = 0.70
RUBRIC_PARTIAL_THRESHOLD = 0.40


def _numeric_close(student_val: float, correct_val: float) -> bool:
    """Compare two numerical answers with relative + absolute tolerance.

    A fixed absolute tolerance is too strict for large values and too loose
    for small ones; combining relative and absolute tolerance handles both.
    """
    return abs(student_val - correct_val) <= max(
        NUMERIC_ABSOLUTE_TOLERANCE,
        NUMERIC_RELATIVE_TOLERANCE * abs(correct_val),
    )


def _score_short_answer(answer_text: str, question: ComprehensionQuestion) -> Optional[float]:
    """Score a short answer against an explicit, structured rubric anchored to
    the verified answer key.

    Returns a 0.0-1.0 score, or None when there is no answer key to judge
    against. A missing key is never interpreted as an incorrect answer.
    """
    correct = (question.correct_answer or "").strip()
    student = (answer_text or "").strip()

    if not correct:
        return None

    rubric = question.rubric or {}
    if isinstance(rubric, dict):
        keywords = rubric.get("keywords")
        if keywords and isinstance(keywords, list) and keywords:
            student_lc = student.lower()
            matched = sum(1 for kw in keywords if str(kw).strip().lower() in student_lc)
            return min(1.0, matched / len(keywords))

    # Fall back to keyword overlap against the verified answer key.
    if student == correct:
        return 1.0
    correct_words = set(correct.lower().split())
    student_words = set(student.lower().split())
    if not correct_words:
        return None
    overlap = len(correct_words & student_words)
    return overlap / len(correct_words)


def _map_score_to_outcome(score: Optional[float]) -> tuple[Optional[bool], bool]:
    """Map a rubric score to (is_correct, is_partial). None stays undetermined."""
    if score is None:
        return None, False
    if score >= RUBRIC_CORRECT_THRESHOLD:
        return True, False
    if score >= RUBRIC_PARTIAL_THRESHOLD:
        return False, True
    return False, False


def submit_answer_and_diagnose(
    db: Session,
    user: User,
    session_id: int,
    answer_submit: AdaptiveAnswerSubmit,
) -> AdaptiveDiagnosisResponse:
    """Submit a student's answer, diagnose it, and return the adapted teaching response."""
    session = get_adaptive_session(db, user, session_id)
    if session is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Adaptive session not found")

    if session.completed:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_400, detail="Session already completed")

    question = None
    if session.current_question_id:
        question = (
            db.query(ComprehensionQuestion)
            .filter(ComprehensionQuestion.id == session.current_question_id)
            .first()
        )

    # Grade the answer deterministically where possible
    is_correct = None
    is_partial = False

    if question:
        if question.question_type == "multiple_choice" and answer_submit.selected_option is not None:
            is_correct = answer_submit.selected_option == question.correct_answer
        elif question.question_type == "true_false" and answer_submit.selected_option is not None:
            is_correct = answer_submit.selected_option == question.correct_answer
        elif question.question_type == "numerical" and answer_submit.answer_text is not None:
            try:
                student_val = float(answer_submit.answer_text.strip())
                correct_val = float((question.correct_answer or "").strip())
                is_correct = _numeric_close(student_val, correct_val)
            except (ValueError, TypeError):
                is_correct = False
        elif question.question_type == "short_answer" and answer_submit.answer_text is not None:
            score = _score_short_answer(answer_submit.answer_text, question)
            is_correct, is_partial = _map_score_to_outcome(score)

    issue_type = _determine_issue_type(is_correct, is_partial, answer_submit.answer_text, question)
    recommended_action = _recommended_action_for_issue(issue_type)

    # Create diagnosis result
    diagnosis = DiagnosisResult(
        session_id=session.id,
        question_id=question.id if question else None,
        answer_text=answer_submit.answer_text,
        is_correct=is_correct,
        is_partial=is_partial,
        issue_type=issue_type,
        explanation=(
            f"Your answer was {'correct' if is_correct is True else 'partially correct' if is_partial else 'incorrect'}. "
            f"Likely issue: {issue_type.replace('_', ' ')}. {recommended_action}"
        ),
        recommended_action=recommended_action,
        source_grounded=bool(question and question.source_evidence_ids),
    )
    db.add(diagnosis)

    # Update session
    session.diagnosis = issue_type
    session.diagnosis_explanation = diagnosis.explanation
    session.current_phase = AdaptiveSessionPhase.ADAPT
    session.adaptation_count += 1

    # If correct, move to track phase
    if is_correct is True:
        session.current_phase = AdaptiveSessionPhase.TRACK

    db.add(session)
    db.commit()
    db.refresh(session)
    db.refresh(diagnosis)

    # Build adapted explanation based on issue type
    adapted_explanation = _build_adapted_explanation(
        db, user, session, question, diagnosis
    )

    # Determine next actions
    can_retry = session.adaptation_count < session.max_adaptations and is_correct is not True
    can_continue = is_correct is True or session.adaptation_count >= session.max_adaptations
    can_exit = True

    # If correct, create/update mastery through the assessment path
    mastery_updated = False
    if is_correct is True and question and question.assessment_question_id:
        # Create an assessment attempt to record this as evidence
        mastery_updated = _record_attempt_for_mastery(
            db, user, session, question
        )

    return AdaptiveDiagnosisResponse(
        session_id=session.id,
        phase=session.current_phase,
        is_correct=is_correct,
        is_partial=is_partial,
        issue_type=issue_type,
        explanation=diagnosis.explanation,
        recommended_action=diagnosis.recommended_action,
        adapted_explanation=adapted_explanation,
        sources=None,
        next_question=None,
        can_retry=can_retry,
        can_continue=can_continue,
        can_exit=can_exit,
        message=diagnosis.explanation,
    )


def _record_attempt_for_mastery(
    db: Session, user: User, session: AdaptiveSession, question: ComprehensionQuestion
) -> bool:
    """Record a correct answer as an assessment attempt so mastery updates
    flow through the existing evidence-based path.

    Idempotent: if mastery was already recorded for this comprehension
    question, the update is not repeated on retries.
    """
    from fastapi import HTTPException

    if getattr(question, "mastery_recorded", False):
        return True

    # Find or create an assessment for this topic
    assessment = None
    if session.topic_id:
        assessment = (
            db.query(Assessment)
            .filter(Assessment.topic_id == session.topic_id, Assessment.user_id == user.id)
            .order_by(Assessment.created_at.desc())
            .first()
        )
    if assessment is None:
        assessment = Assessment(
            user_id=user.id,
            course_id=session.course_id,
            topic_id=session.topic_id,
            title="Adaptive practice assessment",
            description="Auto-created from adaptive teaching session",
            is_ai_generated=True,
        )
        db.add(assessment)
        db.flush()

    # Find or create the assessment question link
    aq = (
        db.query(AssessmentQuestion)
        .filter(AssessmentQuestion.id == question.assessment_question_id)
        .first()
    )
    if aq is None:
        # Create a new assessment question from the comprehension question
        aq = AssessmentQuestion(
            assessment_id=assessment.id,
            question_type=question.question_type,
            stem=question.question_text,
            options=question.options,
            correct_answer=question.correct_answer,
            explanation=None,
            points=question.points,
            order_index=question.order_index,
        )
        db.add(aq)
        db.flush()
        question.assessment_question_id = aq.id
        db.add(question)

    # Create an attempt
    attempt = AssessmentAttempt(
        assessment_id=assessment.id,
        user_id=user.id,
        score=100.0,
        is_complete=True,
        completed_at=_now(),
    )
    db.add(attempt)
    db.flush()

    # Create an answer
    answer = AssessmentAnswer(
        attempt_id=attempt.id,
        question_id=aq.id,
        answer_text="correct",
        is_correct=True,
        points_earned=aq.points,
    )
    db.add(answer)
    db.flush()

    # Update mastery through the existing evidence-based path
    try:
        adaptive_service.update_mastery_from_attempt(db, user.id, attempt)
    except Exception:
        return False

    # Mark mastery as recorded so retries do not duplicate the update
    question.mastery_recorded = True
    db.add(question)
    db.commit()

    return True

def _build_adapted_explanation(
    db: Session,
    user: User,
    session: AdaptiveSession,
    question: Optional[ComprehensionQuestion],
    diagnosis: DiagnosisResult,
) -> Optional[str]:
    """Build an adapted explanation based on the diagnosed issue type and session mode.

    Standard mode: concise, direct explanations using templates.
    Pro Max mode: deeper, step-by-step explanations with more analysis.
    """
    if not question:
        return None

    mode = getattr(session, "mode", "standard") or "standard"
    is_pro_max = mode == "pro_max"

    base_text = question.question_text

    if diagnosis.issue_type == AdaptiveIssueType.CORRECT_UNDERSTANDING:
        if is_pro_max:
            return (
                f"Correct! You understand '{base_text}'. "
                "This indicates solid mastery of the concept. "
                "Here's a deeper look: the concept builds on the foundation you've just demonstrated "
                "and connects to related topics in this course. "
                "Would you like to try a slightly more challenging question to extend your mastery?"
            )
        return (
            f"Correct! You understand '{base_text}'. "
            "Here's a deeper look: the concept builds on the foundation you've just demonstrated. "
            "Would you like to try a slightly more challenging question?"
        )
    if diagnosis.issue_type == AdaptiveIssueType.PARTIAL_UNDERSTANDING:
        if is_pro_max:
            return (
                f"You're on the right track with '{base_text}', but there's a missing piece. "
                f"{diagnosis.recommended_action} "
                "Let me clarify the part you're missing by breaking it down into its core components."
            )
        return (
            f"You're on the right track with '{base_text}', but there's a missing piece. "
            f"{diagnosis.recommended_action} Let me clarify the part you're missing."
        )
    if diagnosis.issue_type == AdaptiveIssueType.CONCEPTUAL_MISUNDERSTANDING:
        if is_pro_max:
            return (
                f"Let me explain '{base_text}' more simply. "
                "Think of it this way: the concept has several interconnected parts. "
                f"{diagnosis.recommended_action} "
                "The key idea is to build from what you already know, then layer the new material on top."
            )
        return (
            f"Let me explain '{base_text}' more simply. Think of it this way: "
            f"{diagnosis.recommended_action} The key idea is to build from what you already know."
        )
    if diagnosis.issue_type == AdaptiveIssueType.INCORRECT_FORMULA:
        if is_pro_max:
            return (
                f"Let's break down the formula for '{base_text}'. "
                f"{diagnosis.recommended_action} "
                "Each variable represents a specific quantity in the problem, and understanding "
                "what each one means is as important as knowing the formula itself."
            )
        return (
            f"Let's break down the formula for '{base_text}'. "
            f"{diagnosis.recommended_action} Each variable represents a specific quantity in the problem."
        )
    if diagnosis.issue_type == AdaptiveIssueType.INCORRECT_PROCEDURE:
        if is_pro_max:
            return (
                f"Here's the correct procedure for '{base_text}', step by step. "
                f"{diagnosis.recommended_action} "
                "Follow each step carefully, and verify your work at each stage before moving on."
            )
        return (
            f"Here's the correct procedure for '{base_text}', step by step. "
            f"{diagnosis.recommended_action} Follow each step carefully."
        )
    if diagnosis.issue_type == AdaptiveIssueType.CALCULATION_MISTAKE:
        if is_pro_max:
            return (
                f"Here's the step-by-step numerical solution for '{base_text}'. "
                f"{diagnosis.recommended_action} "
                "Check each calculation carefully, paying attention to units, signs, and rounding."
            )
        return (
            f"Here's the step-by-step numerical solution for '{base_text}'. "
            f"{diagnosis.recommended_action} Check each calculation carefully."
        )
    if diagnosis.issue_type == AdaptiveIssueType.MISSING_PREREQUISITE:
        if is_pro_max:
            return (
                f"Before tackling '{base_text}', let's review the prerequisite knowledge. "
                f"{diagnosis.recommended_action} "
                "Once you're comfortable with the foundation, we'll return to this topic with a clearer understanding."
            )
        return (
            f"Before tackling '{base_text}', let's review the prerequisite knowledge. "
            f"{diagnosis.recommended_action} Once you're comfortable with the foundation, we'll return to this topic."
        )
    if is_pro_max:
        return (
            f"Let me review '{base_text}' with you in detail. "
            f"{diagnosis.recommended_action} "
            "We'll walk through the concept together, checking understanding at each step."
        )
    return f"Let me review '{base_text}' with you. {diagnosis.recommended_action}"


def complete_adaptive_session(
    db: Session,
    user: User,
    session_id: int,
) -> AdaptiveSessionRead:
    """Mark an adaptive session as completed and finalize mastery tracking."""
    session = get_adaptive_session(db, user, session_id)
    if session is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Adaptive session not found")

    session.completed = True
    session.completed_at = _now()
    session.current_phase = AdaptiveSessionPhase.TRACK
    db.add(session)
    db.commit()
    db.refresh(session)

    return AdaptiveSessionRead.model_validate(session)


def get_adaptive_session_status(
    db: Session, user: User, session_id: int
) -> Optional[AdaptiveSessionStatus]:
    """Get the current status of an adaptive session."""
    session = get_adaptive_session(db, user, session_id)
    if session is None:
        return None

    can_retry = session.adaptation_count < session.max_adaptations and not session.completed
    can_continue = session.completed or session.current_phase == AdaptiveSessionPhase.TRACK
    can_exit = True

    return AdaptiveSessionStatus(
        session_id=session.id,
        phase=session.current_phase,
        adaptation_count=session.adaptation_count,
        max_adaptations=session.max_adaptations,
        completed=session.completed,
        can_retry=can_retry,
        can_continue=can_continue,
        can_exit=can_exit,
    )


def generate_comprehension_question(
    db: Session,
    user: User,
    session: AdaptiveSession,
    source_excerpts: Optional[list[str]] = None,
) -> Optional[ComprehensionQuestion]:
    """Generate or retrieve a comprehension question for the session.

    Prefers existing verified assessment questions for the topic.
    Falls back to creating a lesson-grounded question when a lesson is linked,
    then to a simple AI-grounded placeholder.
    """
    # Try to find an existing verified assessment question for this topic
    if session.topic_id:
        existing = (
            db.query(AssessmentQuestion)
            .join(Assessment, AssessmentQuestion.assessment_id == Assessment.id)
            .filter(
                Assessment.topic_id == session.topic_id,
                Assessment.user_id == user.id,
            )
            .first()
        )
        if existing:
            cq = ComprehensionQuestion(
                session_id=session.id,
                assessment_question_id=existing.id,
                question_text=existing.stem,
                question_type=existing.question_type,
                options=existing.options,
                correct_answer=existing.correct_answer,
                points=existing.points,
                order_index=existing.order_index,
                is_ai_generated=False,
            )
            db.add(cq)
            db.flush()
            return cq

    # If a lesson is linked, ground the question in its content
    if session.lesson_id:
        lesson = db.query(Lesson).filter(Lesson.id == session.lesson_id).first()
        if lesson and lesson.content:
            content = lesson.content
            # Extract a focused question from lesson content
            topic = None
            if session.topic_id:
                topic = db.query(Topic).filter(Topic.id == session.topic_id).first()
            topic_title = topic.title if topic else "this lesson"

            # Create a short-answer question about the lesson's key concept
            cq = ComprehensionQuestion(
                session_id=session.id,
                question_text=(
                    f"Based on the lesson '{lesson.title}', what is the key concept "
                    f"of {topic_title} that you should remember?"
                ),
                question_type="short_answer",
                correct_answer=None,
                rubric={"keywords": [topic_title, "key concept", "remember"]},
                points=1.0,
                order_index=1,
                is_ai_generated=False,
                source_evidence_ids=None,
            )
            db.add(cq)
            db.flush()
            return cq

    # No existing question - create a simple placeholder
    topic = None
    if session.topic_id:
        topic = db.query(Topic).filter(Topic.id == session.topic_id).first()
    topic_title = topic.title if topic else "this topic"

    cq = ComprehensionQuestion(
        session_id=session.id,
        question_text=f"What is the key concept of {topic_title} that you should remember?",
        question_type="short_answer",
        correct_answer=None,
        rubric={"keywords": [topic_title]},
        points=1.0,
        order_index=1,
        is_ai_generated=True,
    )
    db.add(cq)
    db.flush()
    return cq


def get_next_comprehension_question(
    db: Session,
    user: User,
    session: AdaptiveSession,
) -> Optional[ComprehensionQuestion]:
    """Get the next comprehension question for the session, generating one if needed."""
    if session.current_question_id:
        existing = (
            db.query(ComprehensionQuestion)
            .filter(ComprehensionQuestion.id == session.current_question_id)
            .first()
        )
        if existing:
            return existing

    question = generate_comprehension_question(db, user, session)
    if question:
        session.current_question_id = question.id
        session.current_phase = AdaptiveSessionPhase.TEST
        db.add(session)
        db.commit()
        db.refresh(session)
    return question
