"""Adaptive teaching loop API routes.

Implements the Understand → Teach → Test → Diagnose → Adapt → Track cycle.
All endpoints are scoped to the authenticated user's own sessions.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db_session, get_current_user
from app.models.course import User, Course, Lesson
from app.models.student import ComprehensionQuestion
from app.models.study import Topic
from app.schemas.student import (
    AdaptiveStartRequest,
    AdaptiveStartResponse,
    AdaptiveSessionRead,
    AdaptiveQuestionResponse,
    AdaptiveAnswerSubmit,
    AdaptiveDiagnosisResponse,
    AdaptiveSessionStatus,
    ComprehensionQuestionRead,
)
from app.services import adaptive_teaching as adaptive_service

router = APIRouter(prefix="/adaptive", tags=["adaptive-teaching"])


@router.post(
    "/session",
    response_model=AdaptiveStartResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start an adaptive teaching session for a course/lesson.",
)
def start_session(
    request: AdaptiveStartRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return adaptive_service.start_adaptive_session(db, current_user, request)


@router.get(
    "/session/{session_id}",
    response_model=AdaptiveSessionRead,
    summary="Get the current state of an adaptive teaching session.",
)
def get_session(
    session_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    session = adaptive_service.get_adaptive_session(db, current_user, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Adaptive session not found")
    return session


@router.get(
    "/session/{session_id}/status",
    response_model=AdaptiveSessionStatus,
    summary="Get the adaptive session status (phase, retry/continue/exit availability).",
)
def get_session_status(
    session_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    status_info = adaptive_service.get_adaptive_session_status(db, current_user, session_id)
    if status_info is None:
        raise HTTPException(status_code=404, detail="Adaptive session not found")
    return status_info


@router.get(
    "/session/{session_id}/question",
    response_model=AdaptiveQuestionResponse,
    summary="Get the current comprehension question or teaching explanation.",
)
def get_question(
    session_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    session = adaptive_service.get_adaptive_session(db, current_user, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Adaptive session not found")
    if session.completed:
        raise HTTPException(status_code=400, detail="Session already completed")

    phase = session.current_phase

    # Understand phase: return explanation context and move to teach
    if phase == "understand":
        course = (
            db.query(Course)
            .filter(Course.id == session.course_id, Course.owner_id == current_user.id)
            .first()
        )
        lesson = None
        if session.lesson_id:
            lesson = (
                db.query(Lesson).filter(Lesson.id == session.lesson_id).first()
            )
        topic = None
        if session.topic_id:
            topic = db.query(Topic).filter(Topic.id == session.topic_id).first()

        message_parts = [f"Adaptive learning: {course.title if course else 'your course'}"]
        if lesson:
            message_parts.append(f"Lesson: {lesson.title}")
        if topic:
            message_parts.append(f"Topic: {topic.title}")
        message_parts.append(
            "Phase: understand and teach. Review the material, then proceed to a comprehension check."
        )

        session.current_phase = "teach"
        db.add(session)
        db.commit()
        db.refresh(session)

        return AdaptiveQuestionResponse(
            session_id=session.id,
            phase=session.current_phase,
            question=None,
            explanation="\n".join(message_parts),
            sources=None,
            message=". ".join(message_parts),
        )

    # Teach phase: generate a comprehension question and move to test
    if phase == "teach":
        question = adaptive_service.get_next_comprehension_question(db, current_user, session)
        if question is None:
            raise HTTPException(status_code=500, detail="Could not generate a comprehension question")
        return AdaptiveQuestionResponse(
            session_id=session.id,
            phase=session.current_phase,
            question=ComprehensionQuestionRead.model_validate(question),
            explanation=None,
            sources=None,
            message="Answer the comprehension question to check your understanding.",
        )

    # Test phase: return the existing question without generating a new one
    if phase == "test":
        question = None
        if session.current_question_id:
            question = (
                db.query(ComprehensionQuestion)
                .filter(ComprehensionQuestion.id == session.current_question_id)
                .first()
            )
        if question is None:
            question = adaptive_service.get_next_comprehension_question(db, current_user, session)
        if question is None:
            raise HTTPException(status_code=500, detail="Could not generate a comprehension question")
        return AdaptiveQuestionResponse(
            session_id=session.id,
            phase=session.current_phase,
            question=ComprehensionQuestionRead.model_validate(question),
            explanation=None,
            sources=None,
            message="Answer the comprehension question to check your understanding.",
        )

    # Diagnose/adapt/track phases should not be reached via GET
    raise HTTPException(status_code=400, detail=f"Unexpected phase: {phase}")


@router.post(
    "/session/{session_id}/answer",
    response_model=AdaptiveDiagnosisResponse,
    summary="Submit an answer to a comprehension question and receive a diagnosis.",
)
def submit_answer(
    session_id: int,
    answer: AdaptiveAnswerSubmit,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return adaptive_service.submit_answer_and_diagnose(db, current_user, session_id, answer)


@router.post(
    "/session/{session_id}/complete",
    response_model=AdaptiveSessionRead,
    summary="Complete an adaptive teaching session and finalize mastery tracking.",
)
def complete_session(
    session_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return adaptive_service.complete_adaptive_session(db, current_user, session_id)
