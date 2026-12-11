"""Build a compact, privacy-minimised learning context for the AI tutor.

The tutor should adapt to the student's language, course, evidence-based
mastery, and recent assessment performance. Only academic context is sent to
an external provider; email addresses and account identifiers are never
included.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy.orm import Session

from app.models.auth import UserPreference
from app.models.course import Course, User
from app.models.material import UploadedMaterial
from app.models.study import Assessment, AssessmentAttempt, Topic, TopicMastery

_LANGUAGE_NAMES = {
    "en": "English",
    "ar": "Arabic",
    "fr": "French",
    "es": "Spanish",
    "de": "German",
}


@dataclass
class StudentContext:
    language: str = "en"
    difficulty: str = "intermediate"
    course_title: Optional[str] = None
    course_domain: Optional[str] = None
    average_mastery: Optional[float] = None
    evidence_count: int = 0
    strong_topics: list[str] = field(default_factory=list)
    weak_topics: list[str] = field(default_factory=list)
    recent_assessment: Optional[str] = None
    linked_material_count: int = 0

    def prompt_block(self) -> str:
        language_name = _LANGUAGE_NAMES.get(self.language, self.language)
        lines = [
            "Student learning context (adapt tone and depth; do not repeat verbatim):",
            f"- Preferred language: {language_name} ({self.language})",
            f"- Instructional level: {self.difficulty}",
        ]
        if self.course_title:
            domain = f", {self.course_domain}" if self.course_domain else ""
            lines.append(f"- Course: {self.course_title}{domain}")
        if self.average_mastery is None:
            lines.append("- Mastery evidence: none recorded yet")
        else:
            lines.append(
                f"- Mastery evidence: average {self.average_mastery:.2f} across "
                f"{self.evidence_count} topic record(s)"
            )
        if self.strong_topics:
            lines.append(f"- Strong topics: {', '.join(self.strong_topics[:3])}")
        if self.weak_topics:
            lines.append(f"- Topics needing review: {', '.join(self.weak_topics[:3])}")
        if self.recent_assessment:
            lines.append(f"- Recent assessment: {self.recent_assessment}")
        if self.linked_material_count:
            lines.append(
                f"- Uploaded materials linked to this course: {self.linked_material_count}"
            )
        return "\n".join(lines)


def build_student_context(
    db: Session,
    user: User,
    course_id: Optional[int] = None,
) -> StudentContext:
    context = StudentContext()

    preference = (
        db.query(UserPreference)
        .filter(UserPreference.user_id == user.id)
        .first()
    )

    course = None
    if course_id is not None:
        course = (
            db.query(Course)
            .filter(Course.id == course_id, Course.owner_id == user.id)
            .first()
        )

    if preference and preference.language:
        context.language = preference.language
    elif course and course.primary_language:
        context.language = course.primary_language

    if course is not None:
        context.course_title = course.title
        context.course_domain = course.subject_domain

    mastery_query = (
        db.query(TopicMastery, Topic)
        .join(Topic, TopicMastery.topic_id == Topic.id)
        .filter(TopicMastery.user_id == user.id)
    )
    if course is not None:
        mastery_query = mastery_query.filter(Topic.course_id == course.id)
    mastery_rows = mastery_query.order_by(TopicMastery.estimated_mastery.asc()).all()

    if mastery_rows:
        context.evidence_count = sum(
            row.TopicMastery.evidence_count or 0 for row in mastery_rows
        )
        context.average_mastery = sum(
            row.TopicMastery.estimated_mastery or 0.0 for row in mastery_rows
        ) / len(mastery_rows)
        context.weak_topics = [
            row.Topic.title
            for row in mastery_rows
            if (row.TopicMastery.estimated_mastery or 0.0) < 0.6
        ][:5]
        context.strong_topics = [
            row.Topic.title
            for row in reversed(mastery_rows)
            if (row.TopicMastery.estimated_mastery or 0.0) >= 0.75
        ][:5]

    if context.average_mastery is not None:
        if context.average_mastery < 0.4:
            context.difficulty = "beginner"
        elif context.average_mastery < 0.7:
            context.difficulty = "intermediate"
        else:
            context.difficulty = "advanced"

    attempt_query = (
        db.query(AssessmentAttempt, Assessment)
        .join(Assessment, AssessmentAttempt.assessment_id == Assessment.id)
        .filter(
            AssessmentAttempt.user_id == user.id,
            AssessmentAttempt.is_complete.is_(True),
            AssessmentAttempt.score.isnot(None),
        )
    )
    if course is not None:
        attempt_query = attempt_query.filter(Assessment.course_id == course.id)
    recent_attempt = attempt_query.order_by(AssessmentAttempt.completed_at.desc()).first()
    if recent_attempt is not None:
        attempt, assessment = recent_attempt
        context.recent_assessment = (
            f"{assessment.title}: {attempt.score:.0f}%"
        )

    material_query = db.query(UploadedMaterial).filter(
        UploadedMaterial.user_id == user.id,
        UploadedMaterial.status == "completed",
    )
    if course is not None:
        material_query = material_query.filter(UploadedMaterial.course_id == course.id)
    context.linked_material_count = material_query.count()

    return context
