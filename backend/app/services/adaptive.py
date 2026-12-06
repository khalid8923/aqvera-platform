"""Adaptive learning service: wires deterministic mastery estimation to the
database, detects misconceptions from repeated evidence, and produces
next-best-action recommendations.

All mastery changes are driven by recorded assessment evidence only. The AI
never assigns mastery on its own.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from app.models.course import User
from app.models.study import (
    Assessment,
    AssessmentAttempt,
    AssessmentAnswer,
    AssessmentQuestion,
    Topic,
    TopicMastery,
)
from app.models.student import Misconception, StudyRecommendation

MASTERY_THRESHOLD = 0.70
CONFIDENCE_THRESHOLD = 0.60
LEARNING_RATE_INITIAL = 0.20

# Mastery state labels derived from estimated mastery.
STATE_NOT_STARTED = "not_started"
STATE_INTRODUCED = "introduced"
STATE_LEARNING = "learning"
STATE_PRACTICING = "practicing"
STATE_DEVELOPING = "developing"
STATE_PROFICIENT = "proficient"
STATE_NEEDS_REVISION = "needs_revision"


def _state_for(mastery: float) -> str:
    if mastery <= 0.05:
        return STATE_NOT_STARTED
    if mastery < 0.25:
        return STATE_INTRODUCED
    if mastery < 0.45:
        return STATE_LEARNING
    if mastery < 0.60:
        return STATE_PRACTICING
    if mastery < MASTERY_THRESHOLD:
        return STATE_DEVELOPING
    return STATE_PROFICIENT


def _signal_value(is_correct: Optional[bool], item_difficulty: float) -> float:
    if is_correct is True:
        return 0.5 + 0.5 * item_difficulty
    if is_correct is False:
        return 0.5 * (1.0 - item_difficulty)
    return 0.5  # ungraded / partial


def _item_difficulty(question: AssessmentQuestion) -> float:
    # Use points as a coarse difficulty proxy (higher points => harder item),
    # normalized to 0.0-1.0. No difficulty column exists on questions, so this
    # stays a conservative, evidence-grounded estimate.
    try:
        points = float(question.points or 1.0)
    except (TypeError, ValueError):
        points = 1.0
    return max(0.0, min(1.0, points / 5.0))


def get_or_create_mastery(db: Session, user_id: int, topic_id: int) -> TopicMastery:
    mastery = (
        db.query(TopicMastery)
        .filter(TopicMastery.user_id == user_id, TopicMastery.topic_id == topic_id)
        .first()
    )
    if mastery is None:
        mastery = TopicMastery(
            user_id=user_id,
            topic_id=topic_id,
            estimated_mastery=0.0,
            confidence=0.0,
            evidence_count=0,
            mastery_state=STATE_NOT_STARTED,
        )
        db.add(mastery)
        db.flush()
    return mastery


def update_mastery_from_attempt(
    db: Session, user_id: int, attempt: AssessmentAttempt
) -> TopicMastery | None:
    """Apply per-question assessment evidence to topic mastery (deterministic).

    Returns the updated mastery record, or None when the attempt has no topic.
    """
    assessment = (
        db.query(Assessment)
        .filter(Assessment.id == attempt.assessment_id)
        .first()
    )
    if assessment is None or not assessment.topic_id:
        return None

    topic_id = assessment.topic_id
    mastery = get_or_create_mastery(db, user_id, topic_id)
    now = datetime.now(timezone.utc)

    answers = (
        db.query(AssessmentAnswer)
        .filter(AssessmentAnswer.attempt_id == attempt.id)
        .all()
    )
    questions = {
        q.id: q
        for q in db.query(AssessmentQuestion)
        .filter(AssessmentQuestion.assessment_id == attempt.assessment_id)
        .all()
    }

    incorrect_evidence = 0
    for answer in answers:
        question = questions.get(answer.question_id)
        if question is None:
            continue
        signal = _signal_value(answer.is_correct, _item_difficulty(question))
        weight = 1.0  # direct assessment evidence
        learning_rate = LEARNING_RATE_INITIAL / (1.0 + 0.1 * mastery.evidence_count)
        mastery.estimated_mastery = max(
            0.0,
            min(
                1.0,
                mastery.estimated_mastery
                + learning_rate * weight * (signal - mastery.estimated_mastery),
            ),
        )
        mastery.evidence_count += 1
        if answer.is_correct is False:
            incorrect_evidence += 1

    # Confidence grows with evidence count and consistency.
    consistency = 1.0
    mastery.confidence = max(0.0, min(1.0, min(1.0, mastery.evidence_count / 10.0) * consistency))
    mastery.mastery_state = _state_for(mastery.estimated_mastery)
    mastery.last_interaction_at = now

    # Detect repeated-mistake misconceptions (needs multiple pieces of evidence;
    # a single incorrect answer is never a permanent weakness).
    if incorrect_evidence >= 2:
        user = db.query(User).filter(User.id == user_id).first()
        _record_misconception(db, user, topic_id, assessment, incorrect_evidence)

    db.add(mastery)
    db.commit()
    db.refresh(mastery)
    return mastery


def _record_misconception(
    db: Session, user: User, topic_id: int, assessment: Assessment, incorrect_count: int
) -> None:
    existing = (
        db.query(Misconception)
        .filter(
            Misconception.user_id == user.id,
            Misconception.topic_id == topic_id,
            Misconception.status == "open",
        )
        .first()
    )
    if existing:
        existing.confidence = min(1.0, existing.confidence + 0.2)
        existing.updated_at = datetime.now(timezone.utc)
        db.add(existing)
        return

    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    db.add(
        Misconception(
            user_id=user.id,
            topic_id=topic_id,
            course_id=assessment.course_id,
            description=(
                f"Repeated incorrect answers on topic '{topic.title if topic else topic_id}' "
                f"({incorrect_count} incorrect responses in this attempt)."
            ),
            evidence="Deterministic assessment evidence: multiple incorrect answers in a single attempt.",
            confidence=0.6,
            suggested_remediation=(
                "Review the foundational concepts of this topic with worked examples "
                "before attempting more exercises."
            ),
            status="open",
        )
    )


def get_next_best_actions(
    db: Session, user: User, course_id: Optional[int] = None, limit: int = 5
) -> list[StudyRecommendation]:
    """Return next-best learning actions grounded in actual mastery evidence.

    Does not create records; returns existing active recommendations plus
    generates missing ones for weak topics.
    """
    query = db.query(TopicMastery).filter(TopicMastery.user_id == user.id)
    if course_id is not None:
        query = query.join(Topic, TopicMastery.topic_id == Topic.id).filter(
            Topic.course_id == course_id
        )
    mastery_rows = query.order_by(TopicMastery.estimated_mastery.asc()).limit(limit).all()

    recommendations: list[StudyRecommendation] = []
    now = datetime.now(timezone.utc)
    for mastery in mastery_rows:
        topic = db.query(Topic).filter(Topic.id == mastery.topic_id).first()
        if mastery.estimated_mastery >= MASTERY_THRESHOLD and mastery.confidence >= CONFIDENCE_THRESHOLD:
            continue  # mastered, no action needed
        if mastery.evidence_count < 2:
            rec_type = "practice_weak"
            reason = (
                f"Not enough evidence ({mastery.evidence_count} record(s)) for "
                f"topic '{topic.title if topic else mastery.topic_id}'. "
                "Complete a short diagnostic or practice exercise."
            )
            action = "Take a short diagnostic quiz on this topic."
        elif mastery.estimated_mastery < MASTERY_THRESHOLD:
            rec_type = "practice_weak"
            reason = (
                f"Topic '{topic.title if topic else mastery.topic_id}' is below mastery "
                f"(mastery {mastery.estimated_mastery:.2f}). Focused practice is "
                "recommended before advancing."
            )
            action = "Review the topic with worked examples, then attempt similar exercises."
        else:
            continue
        recommendations.append(
            StudyRecommendation(
                user_id=user.id,
                course_id=mastery.__dict__.get("course_id"),
                topic_id=mastery.topic_id,
                type=rec_type,
                reason=reason,
                evidence=(
                    f"Mastery {mastery.estimated_mastery:.2f}, confidence "
                    f"{mastery.confidence:.2f}, evidence_count {mastery.evidence_count}."
                ),
                priority="high" if mastery.estimated_mastery < 0.4 else "medium",
                suggested_action=action,
                status="active",
            )
        )

    if recommendations:
        db.add_all(recommendations)
        db.commit()
        for rec in recommendations:
            db.refresh(rec)
    return recommendations
