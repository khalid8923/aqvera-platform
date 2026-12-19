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
from app.models.adaptive_learning import (
    AcademicDomain,
    Concept,
    DiagnosticResult,
    StudentConceptMastery,
    LearningPath,
    LearningPathStep,
)
from app.services.domain_service import get_domain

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
            .filter(Course.id == course_id)
            .filter(Course.is_archived == False)  # noqa: E712
            .filter(
                (Course.owner_id == user.id) | (Course.is_published == True)  # noqa: E712
            )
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


def build_tutor_context(
    db: Session,
    user: User,
    course_id: Optional[int] = None,
    domain_key: Optional[str] = None,
) -> str:
    """Build a context block for the AI tutor that includes the diagnosed level,
    active learning path, concept mastery, and misconceptions.

    Privacy-minimised: only academic context is sent to the provider.
    """
    base = build_student_context(db=db, user=user, course_id=course_id)
    lines = [base.prompt_block()]

    domain = None
    if domain_key:
        domain = get_domain(db, domain_key)
        if domain:
            lines.append(f"- Academic domain: {domain.label} ({domain.key})")

    # Diagnosed level and gaps from the most recent completed diagnostic.
    latest_diagnostic = (
        db.query(DiagnosticResult)
        .filter(DiagnosticResult.user_id == user.id)
        .order_by(DiagnosticResult.created_at.desc())
        .first()
    )
    if latest_diagnostic and domain:
        latest_diagnostic = (
            db.query(DiagnosticResult)
            .filter(
                DiagnosticResult.user_id == user.id,
                DiagnosticResult.domain_id == domain.id,
            )
            .order_by(DiagnosticResult.created_at.desc())
            .first()
        )
    if latest_diagnostic:
        lines.append(f"- Diagnosed level: {latest_diagnostic.level} (confidence {latest_diagnostic.confidence:.2f})")
        if latest_diagnostic.missing_prerequisites:
            lines.append(f"- Missing prerequisites: {', '.join(latest_diagnostic.missing_prerequisites)}")
        if latest_diagnostic.weaknesses:
            lines.append(f"- Weak concepts: {', '.join(latest_diagnostic.weaknesses[:5])}")
        if latest_diagnostic.misconceptions:
            lines.append(f"- Misconceptions to address: {', '.join(latest_diagnostic.misconceptions[:5])}")

    # Active learning path and next step.
    active_path = (
        db.query(LearningPath)
        .filter(LearningPath.user_id == user.id, LearningPath.status == "active")
        .order_by(LearningPath.created_at.desc())
        .first()
    )
    if active_path:
        lines.append(f"- Active learning path: {active_path.title} (starting level {active_path.starting_level})")
        next_step = (
            db.query(LearningPathStep)
            .filter(LearningPathStep.path_id == active_path.id, LearningPathStep.status == "pending")
            .order_by(LearningPathStep.order_index.asc())
            .first()
        )
        if next_step and next_step.concept:
            lines.append(f"- Next recommended step: {next_step.concept.label} ({next_step.step_type})")
            if next_step.rationale:
                lines.append(f"- Why: {next_step.rationale}")

    # Concept mastery summary.
    mastery_rows = (
        db.query(StudentConceptMastery)
        .filter(StudentConceptMastery.user_id == user.id)
        .order_by(StudentConceptMastery.estimated_mastery.asc())
        .all()
    )
    if mastery_rows:
        weak_labels = []
        strong_labels = []
        for m in mastery_rows:
            concept = db.query(Concept).filter(Concept.id == m.concept_id).first()
            label = concept.label if concept else f"concept {m.concept_id}"
            if (m.estimated_mastery or 0.0) < 0.6 and len(weak_labels) < 5:
                weak_labels.append(label)
            if (m.estimated_mastery or 0.0) >= 0.75 and len(strong_labels) < 5:
                strong_labels.append(label)
        if weak_labels:
            lines.append("- Concepts needing review: " + ", ".join(weak_labels))
        if strong_labels:
            lines.append("- Concepts mastered: " + ", ".join(strong_labels))

    return "\n".join(lines)

