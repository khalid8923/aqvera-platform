"""Student intelligence services: teaching preferences and learning profile.

Explicit preferences always take priority over inferred suggestions.
Per-conversation overrides never silently change permanent preferences.
"""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from app.models.course import User
from app.models.student import (
    MemoryRecord,
    Misconception,
    StudentProfile,
    TeachingPreference,
)
from app.schemas.student import (
    MemoryRecordCreate,
    MemoryRecordRead,
    MisconceptionCreate,
    MisconceptionRead,
    OnboardingStatus,
    StudentProfileUpdate,
    StudentProfileRead,
    TeachingPreferenceUpdate,
    TeachingPreferenceRead,
)


def get_teaching_preference(db: Session, user: User) -> Optional[TeachingPreference]:
    return (
        db.query(TeachingPreference)
        .filter(TeachingPreference.user_id == user.id)
        .first()
    )


def upsert_teaching_preference(
    db: Session, user: User, pref_in: TeachingPreferenceUpdate
) -> TeachingPreference:
    pref = get_teaching_preference(db, user)
    if pref is None:
        pref = TeachingPreference(user_id=user.id)
        db.add(pref)

    data = pref_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(pref, field, value)

    db.commit()
    db.refresh(pref)
    return pref


def reset_teaching_preference(db: Session, user: User) -> TeachingPreference:
    pref = get_teaching_preference(db, user)
    if pref is None:
        pref = TeachingPreference(user_id=user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
        return pref

    defaults = {
        "explanation_depth": "standard",
        "teaching_style": "step_by_step",
        "response_format": "structured_explanations",
        "language": "en",
        "learning_pace": "normal",
        "difficulty": "adaptive",
        "teaching_interaction": "explain_then_practice",
    }
    for field, value in defaults.items():
        setattr(pref, field, value)
    pref.per_conversation_overrides = None
    db.commit()
    db.refresh(pref)
    return pref


def get_student_profile(db: Session, user: User) -> Optional[StudentProfile]:
    return (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == user.id)
        .first()
    )


def upsert_student_profile(
    db: Session, user: User, profile_in: StudentProfileUpdate
) -> StudentProfile:
    profile = get_student_profile(db, user)
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)

    data = profile_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(profile, field, value)

    profile.profile_updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(profile)
    return profile


def get_onboarding_status(db: Session, user: User) -> OnboardingStatus:
    profile = get_student_profile(db, user)
    if profile is None:
        return OnboardingStatus(
            onboarding_completed=False,
            onboarding_step=None,
            profile=None,
        )
    return OnboardingStatus(
        onboarding_completed=profile.onboarding_completed,
        onboarding_step=profile.onboarding_step,
        profile=StudentProfileRead.model_validate(profile),
    )


def complete_onboarding(
    db: Session, user: User
) -> StudentProfile:
    profile = get_student_profile(db, user)
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)

    profile.onboarding_completed = True
    profile.onboarding_step = None
    profile.profile_updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(profile)
    return profile


def save_onboarding_progress(
    db: Session, user: User, step: Optional[str], profile_in: StudentProfileUpdate
) -> StudentProfile:
    """Save partial onboarding progress for a step, marking current step."""
    profile = get_student_profile(db, user)
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)

    data = profile_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(profile, field, value)

    if step is not None:
        profile.onboarding_step = step
    profile.profile_updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(profile)
    return profile


# ---------------------------------------------------------------------------
# Memory records (scoped, inspectable, controllable)
# ---------------------------------------------------------------------------

def list_memory_records(
    db: Session, user: User, scope: Optional[str] = None, course_id: Optional[int] = None
) -> list[MemoryRecord]:
    query = db.query(MemoryRecord).filter(MemoryRecord.user_id == user.id)
    if scope:
        query = query.filter(MemoryRecord.scope == scope)
    if course_id is not None:
        query = query.filter(MemoryRecord.course_id == course_id)
    return query.order_by(MemoryRecord.created_at.desc()).all()


def create_memory_record(
    db: Session, user: User, record_in: MemoryRecordCreate
) -> MemoryRecord:
    record = MemoryRecord(
        user_id=user.id,
        scope=record_in.scope,
        course_id=record_in.course_id,
        topic_id=record_in.topic_id,
        content=record_in.content,
        source=record_in.source,
        confidence=record_in.confidence if record_in.confidence is not None else 1.0,
        is_explicit=record_in.is_explicit if record_in.is_explicit is not None else False,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def update_memory_record(
    db: Session, user: User, record_id: int, updates: dict
) -> Optional[MemoryRecord]:
    record = (
        db.query(MemoryRecord)
        .filter(MemoryRecord.id == record_id, MemoryRecord.user_id == user.id)
        .first()
    )
    if record is None:
        return None
    for field, value in updates.items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    return record


def delete_memory_record(db: Session, user: User, record_id: int) -> bool:
    record = (
        db.query(MemoryRecord)
        .filter(MemoryRecord.id == record_id, MemoryRecord.user_id == user.id)
        .first()
    )
    if record is None:
        return False
    db.delete(record)
    db.commit()
    return True


# ---------------------------------------------------------------------------
# Misconceptions
# ---------------------------------------------------------------------------

def list_misconceptions(db: Session, user: User) -> list[Misconception]:
    return (
        db.query(Misconception)
        .filter(Misconception.user_id == user.id)
        .order_by(Misconception.created_at.desc())
        .all()
    )


def create_misconception_record(
    db: Session, user: User, misconception_in: MisconceptionCreate
) -> Misconception:
    misconception = Misconception(
        user_id=user.id,
        topic_id=misconception_in.topic_id,
        course_id=misconception_in.course_id,
        description=misconception_in.description,
        evidence=misconception_in.evidence,
        confidence=misconception_in.confidence if misconception_in.confidence is not None else 0.0,
        suggested_remediation=misconception_in.suggested_remediation,
        status=misconception_in.status or "open",
    )
    db.add(misconception)
    db.commit()
    db.refresh(misconception)
    return misconception


def update_misconception_status(
    db: Session, user: User, misconception_id: int, status: str
) -> Optional[Misconception]:
    misconception = (
        db.query(Misconception)
        .filter(Misconception.id == misconception_id, Misconception.user_id == user.id)
        .first()
    )
    if misconception is None:
        return None
    misconception.status = status
    if status in ("remediated", "dismissed"):
        misconception.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(misconception)
    return misconception
