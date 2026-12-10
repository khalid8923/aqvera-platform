"""Student intelligence API routes: teaching preferences and learning profile."""

from pydantic import BaseModel
from typing import Optional
from fastapi import APIRouter, Body, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db_session, get_current_user
from app.models.course import User
from app.schemas.student import (
    MemoryRecordCreate,
    MemoryRecordRead,
    MisconceptionCreate,
    MisconceptionRead,
    StudyRecommendationRead,
    TeachingPreferenceRead,
    TeachingPreferenceUpdate,
    StudentProfileRead,
    StudentProfileUpdate,
    OnboardingStatus,
)
from app.services import student_preferences as prefs_service
from app.services import adaptive as adaptive_service

router = APIRouter(prefix="/student", tags=["student"])


@router.get(
    "/preferences",
    response_model=TeachingPreferenceRead,
    summary="Get the authenticated student's teaching preferences.",
)
def get_preferences(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    pref = prefs_service.get_teaching_preference(db, current_user)
    if pref is None:
        raise HTTPException(status_code=404, detail="Teaching preferences not found")
    return pref


@router.put(
    "/preferences",
    response_model=TeachingPreferenceRead,
    summary="Create or update the authenticated student's teaching preferences.",
)
def upsert_preferences(
    pref_in: TeachingPreferenceUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.upsert_teaching_preference(db, current_user, pref_in)


@router.post(
    "/preferences/reset",
    response_model=TeachingPreferenceRead,
    summary="Reset teaching preferences to defaults.",
)
def reset_preferences(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.reset_teaching_preference(db, current_user)


@router.get(
    "/profile",
    response_model=StudentProfileRead,
    summary="Get the authenticated student's learning profile.",
)
def get_profile(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    profile = prefs_service.get_student_profile(db, current_user)
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return profile


@router.put(
    "/profile",
    response_model=StudentProfileRead,
    summary="Create or update the authenticated student's learning profile.",
)
def upsert_profile(
    profile_in: StudentProfileUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.upsert_student_profile(db, current_user, profile_in)


@router.get(
    "/onboarding/status",
    response_model=OnboardingStatus,
    summary="Get the authenticated student's onboarding completion status and profile.",
)
def get_onboarding_status(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.get_onboarding_status(db, current_user)


class OnboardingSaveRequest(BaseModel):
    profile: StudentProfileUpdate
    step: Optional[str] = None


@router.post(
    "/onboarding/save",
    response_model=StudentProfileRead,
    summary="Save partial onboarding progress for the current step.",
)
def save_onboarding_progress(
    request: OnboardingSaveRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.save_onboarding_progress(
        db, current_user, step=request.step, profile_in=request.profile
    )


@router.post(
    "/onboarding/complete",
    response_model=StudentProfileRead,
    summary="Mark the authenticated student's onboarding as completed.",
)
def complete_onboarding(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.complete_onboarding(db, current_user)


@router.get(
    "/recommendations",
    response_model=list[StudyRecommendationRead],
    summary="Next-best learning actions grounded in actual mastery evidence.",
)
def list_recommendations(
    course_id: Optional[int] = Query(None),
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return adaptive_service.get_next_best_actions(db, current_user, course_id=course_id, limit=limit)


@router.get(
    "/memory",
    response_model=list[MemoryRecordRead],
    summary="List the authenticated student's scoped memory records.",
)
def list_memory(
    scope: Optional[str] = Query(None),
    course_id: Optional[int] = Query(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.list_memory_records(db, current_user, scope=scope, course_id=course_id)


@router.post(
    "/memory",
    response_model=MemoryRecordRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a memory record for the authenticated student.",
)
def create_memory(
    record_in: MemoryRecordCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.create_memory_record(db, current_user, record_in)


@router.patch(
    "/memory/{record_id}",
    response_model=MemoryRecordRead,
    summary="Update a memory record owned by the authenticated student.",
)
def update_memory(
    record_id: int,
    updates: dict,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    record = prefs_service.update_memory_record(db, current_user, record_id, updates)
    if record is None:
        raise HTTPException(status_code=404, detail="Memory record not found")
    return record


@router.delete(
    "/memory/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a memory record owned by the authenticated student.",
)
def delete_memory(
    record_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    ok = prefs_service.delete_memory_record(db, current_user, record_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Memory record not found")
    return None


@router.get(
    "/misconceptions",
    response_model=list[MisconceptionRead],
    summary="List the authenticated student's detected misconceptions.",
)
def list_misconceptions(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.list_misconceptions(db, current_user)


@router.post(
    "/misconceptions",
    response_model=MisconceptionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a misconception for the authenticated student.",
)
def create_misconception(
    misconception_in: MisconceptionCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return prefs_service.create_misconception_record(db, current_user, misconception_in)


@router.patch(
    "/misconceptions/{misconception_id}/status",
    response_model=MisconceptionRead,
    summary="Update the status of a misconception owned by the authenticated student.",
)
def update_misconception_status(
    misconception_id: int,
    status: str = Body(..., embed=True),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    misconception = prefs_service.update_misconception_status(
        db, current_user, misconception_id, status
    )
    if misconception is None:
        raise HTTPException(status_code=404, detail="Misconception not found")
    return misconception
