"""Student diagnostic assessment API.

Starts an adaptive diagnostic session for an academic domain, accepts answers,
and returns the diagnosed level, strengths, weaknesses, misconceptions, and
missing prerequisites. All student-scoped data is owned by the authenticated user.
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.core.deps import get_db_session, get_current_user
from app.models.course import User
from app.schemas.diagnostic import (
    DiagnosticStartRequest,
    DiagnosticNextResponse,
    DiagnosticAnswerSubmit,
    DiagnosticResultResponse,
    DiagnosticQuestionResponse,
)
from app.services.diagnostic_service import (
    start_diagnostic_session,
    submit_diagnostic_answer,
    get_diagnostic_result,
)

router = APIRouter(prefix="/diagnostic", tags=["diagnostic"])


@router.post("/session", response_model=DiagnosticNextResponse, status_code=201, summary="Start a diagnostic session for a domain.")
def start_session(
    request: DiagnosticStartRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    try:
        outcome = start_diagnostic_session(
            db,
            current_user,
            request.domain_key,
            educational_background=request.educational_background,
            self_assessment=request.self_assessment,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    question_payload = (
        DiagnosticQuestionResponse.model_validate(outcome.question.__dict__)
        if outcome.question is not None
        else None
    )
    response = DiagnosticNextResponse(
        session_id=outcome.session_id,
        status=outcome.status,
        question=question_payload,
        completed=outcome.completed,
        result=outcome.result,
        message=outcome.message,
    )
    if outcome.session_id == 0:
        return JSONResponse(status_code=200, content=jsonable_encoder(response))
    return response


@router.post("/session/{session_id}/answer", response_model=DiagnosticNextResponse, summary="Submit a diagnostic answer.")
def submit_answer(
    session_id: int,
    answer: DiagnosticAnswerSubmit,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    from app.models.adaptive_learning import DiagnosticSession

    session = (
        db.query(DiagnosticSession)
        .filter(DiagnosticSession.id == session_id, DiagnosticSession.user_id == current_user.id)
        .first()
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Diagnostic session not found")
    try:
        outcome = submit_diagnostic_answer(
            db,
            session_id,
            answer_text=answer.answer_text,
            selected_option=answer.selected_option,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    question_payload = (
        DiagnosticQuestionResponse.model_validate(outcome.question.__dict__)
        if outcome.question is not None
        else None
    )
    return DiagnosticNextResponse(
        session_id=outcome.session_id,
        status=outcome.status,
        question=question_payload,
        completed=outcome.completed,
        result=outcome.result,
        message=outcome.message,
    )


@router.get("/session/{session_id}/result", response_model=DiagnosticResultResponse, summary="Get the diagnostic result for a session.")
def get_result(
    session_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    from app.models.adaptive_learning import DiagnosticSession

    session = (
        db.query(DiagnosticSession)
        .filter(DiagnosticSession.id == session_id, DiagnosticSession.user_id == current_user.id)
        .first()
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Diagnostic session not found")
    result = get_diagnostic_result(db, session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Diagnostic result not found")
    if "status" in result:
        return DiagnosticResultResponse(
            session_id=session_id,
            level="beginner",
            confidence=0.0,
            strengths=[],
            weaknesses=[],
            misconceptions=[],
            missing_prerequisites=[],
            concept_levels={},
            assessed_count=0,
        )
    return DiagnosticResultResponse(
        session_id=session_id,
        level=result["level"],
        confidence=result["confidence"],
        strengths=result["strengths"],
        weaknesses=result["weaknesses"],
        misconceptions=result["misconceptions"],
        missing_prerequisites=result["missing_prerequisites"],
        concept_levels=result["concept_levels"],
        assessed_count=result["assessed_count"],
    )


@router.get("/result", response_model=DiagnosticResultResponse, summary="Get the latest completed diagnostic result for a domain.")
def get_latest_result(
    domain_key: str,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    from app.models.adaptive_learning import DiagnosticSession, DiagnosticResult
    from app.services.domain_service import get_domain

    domain = get_domain(db, domain_key)
    if domain is None:
        raise HTTPException(status_code=404, detail="Domain not found")
    result = (
        db.query(DiagnosticResult)
        .filter(
            DiagnosticResult.user_id == current_user.id,
            DiagnosticResult.domain_id == domain.id,
        )
        .order_by(DiagnosticResult.created_at.desc())
        .first()
    )
    if result is None:
        raise HTTPException(status_code=404, detail="No completed diagnostic result for this domain")
    return DiagnosticResultResponse(
        session_id=result.session_id,
        level=result.level,
        confidence=result.confidence,
        strengths=result.strengths or [],
        weaknesses=result.weaknesses or [],
        misconceptions=result.misconceptions or [],
        missing_prerequisites=result.missing_prerequisites or [],
        concept_levels=result.concept_levels or {},
        assessed_count=len(result.concept_levels or {}),
    )
