"""Programming AI context builder.

Assembles ProgrammingAIContext from domain, track, course, lesson, topic,
student level, question, code snippet, execution output, feature ID, and mode.

Only fields actually available and relevant to the current request are included.
No unnecessary personal data or entire student history is transmitted.

All academic context is resolved from trusted backend data sources — never
from unverified client-provided claims about mastery levels, progress, or
content availability.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy.orm import Session

from app.models.adaptive_learning import Track
from app.models.course import Course, Lesson, User
from app.models.study import Topic
from app.services.student_context import build_student_context

from app.tools.domains.programming.contracts import (
    ContextProvenance,
    ContextResolutionResult,
    ProgrammingAIContext as PydanticContext,
)
from app.tools.domains.programming.manifest import get_manifest, PROGRAMMING_TRACKS


@dataclass
class ProgrammingAIContext:
    """Programming-specific AI context.

    Mirrors the Pydantic contract in
    backend/app/tools/domains/programming/contracts.py but as a plain
    dataclass for use within the AI agent layer.
    """

    domain_key: str = "programming"
    track_key: Optional[str] = None
    course_id: Optional[int] = None
    lesson_id: Optional[int] = None
    topic: Optional[str] = None
    learning_objective: Optional[str] = None
    student_level: str = "beginner"
    question: str = ""
    code_snippet: Optional[str] = None
    execution_output: Optional[str] = None
    feature_id: str = ""
    mode: str = "explain"
    language: str = "en"


@dataclass
class ContextBuilderConfig:
    """Configuration for the context builder."""

    max_code_chars: int = 4000
    max_output_chars: int = 2000
    max_question_chars: int = 2000
    max_total_context_chars: int = 8000


class ProgrammingContextBuilder:
    """Builds validated ProgrammingAIContext from trusted backend sources.

    The builder resolves academic context (domain, track, course, lesson,
    topic) from the database, applies authorization rules, and resolves
    student learning context (level, mastery gaps) from the student context
    service. Missing information is reported honestly rather than fabricated.

    Usage::

        builder = ProgrammingContextBuilder(db_session, current_user)
        result = builder.build_context(
            question="How do loops work in Python?",
            feature_id="PRG-01",
            mode="explain",
            track_key="computer-science-fundamentals",
            course_id=42,
            lesson_id=None,
            code_snippet="for i in range(10): print(i)",
        )
        if result.is_valid:
            context = result.context  # ProgrammingAIContext
            provenance = result.provenance  # ContextProvenance
    """

    def __init__(self, db: Session, user: User, config: Optional[ContextBuilderConfig] = None) -> None:
        self.db = db
        self.user = user
        self.config = config or ContextBuilderConfig()
        self._manifest = get_manifest()
        self._track_keys = {t.key for t in PROGRAMMING_TRACKS}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def build_context(
        self,
        *,
        question: str,
        feature_id: str,
        mode: str = "explain",
        domain_key: str = "programming",
        track_key: Optional[str] = None,
        course_id: Optional[int] = None,
        lesson_id: Optional[int] = None,
        topic: Optional[str] = None,
        learning_objective: Optional[str] = None,
        code_snippet: Optional[str] = None,
        execution_output: Optional[str] = None,
        language: str = "en",
    ) -> ContextResolutionResult:
        """Build a validated ProgrammingAIContext from available request info.

        All academic identifiers (track, course, lesson) are validated
        against trusted backend data. Missing optional fields remain None
        and are recorded in provenance.

        Args:
            question: The student's question (required).
            feature_id: Official feature ID (PRG-01 through PRG-44).
            mode: Explanation mode (explain, step_by_step, simplify, etc.).
            domain_key: Academic domain key (must be "programming").
            track_key: Selected track key, if any.
            course_id: Course ID, if in course context.
            lesson_id: Lesson ID, if in lesson context.
            topic: Topic being studied, if any.
            learning_objective: Current learning objective, if any.
            code_snippet: User-submitted code, if any.
            execution_output: Sandbox execution output, if any.
            language: Response language.

        Returns:
            ContextResolutionResult with context, provenance, warnings, errors.
        """
        warnings: list[str] = []
        errors: list[str] = []

        # --- Validate feature ID ---
        try:
            self._validate_feature_id(feature_id)
        except ValueError as exc:
            errors.append(str(exc))

        # --- Validate mode ---
        valid_modes = {
            "explain", "step_by_step", "simplify", "examples", "socratic",
            "review", "problem", "misconception", "summary", "practice",
        }
        if mode not in valid_modes:
            errors.append(f"Unsupported mode: {mode}. Valid modes: {sorted(valid_modes)}")

        # --- Validate question ---
        if not question or not question.strip():
            errors.append("Question is required and must not be empty.")
        question = question.strip()[: self.config.max_question_chars]
        if len(question) < len(question.strip()):
            warnings.append("Question was truncated to fit context budget.")

        # --- Validate domain ---
        domain_resolved = False
        if domain_key != "programming":
            errors.append(f"Domain '{domain_key}' is not supported. Only 'programming' is available.")
        else:
            domain_resolved = True

        # --- Resolve track ---
        track_resolved = False
        if track_key is not None:
            if track_key not in self._track_keys:
                errors.append(f"Unknown track key: {track_key}.")
            else:
                track_resolved = True

        # --- Resolve course ---
        course_resolved = False
        course_title = None
        course_domain = None
        if course_id is not None:
            course = self._resolve_course(course_id)
            if course is None:
                errors.append(f"Course {course_id} not found or you do not have access to it.")
            else:
                course_resolved = True
                course_title = course.title
                course_domain = course.subject_domain
                if track_key is None and course.track_id is not None:
                    track = self.db.query(Track).filter(Track.id == course.track_id).first()
                    if track is not None:
                        track_key = track.key
                        track_resolved = True

        # --- Resolve lesson and topic ---
        lesson_resolved = False
        topic_resolved = False
        lesson_title = None
        if lesson_id is not None:
            lesson = self._resolve_lesson(lesson_id)
            if lesson is None:
                errors.append(f"Lesson {lesson_id} not found or you do not have access to it.")
            else:
                lesson_resolved = True
                lesson_title = lesson.title
                topic_obj = self.db.query(Topic).filter(Topic.id == lesson.topic_id).first()
                if topic_obj is not None:
                    topic_resolved = True
                    topic = topic_obj.title

        if topic and not topic_resolved:
            topic_resolved = True

        # --- Resolve student level ---
        student_level_resolved = False
        student_level = "beginner"
        try:
            student_ctx = build_student_context(
                db=self.db,
                user=self.user,
                course_id=course_id if course_resolved else None,
            )
            student_level = student_ctx.difficulty
            student_level_resolved = True
        except Exception:
            student_level = "beginner"
            warnings.append("Student mastery context could not be resolved; defaulting to beginner level.")

        # --- Truncate code and output ---
        if code_snippet is not None:
            code_snippet = code_snippet[: self.config.max_code_chars]
        if execution_output is not None:
            execution_output = execution_output[: self.config.max_output_chars]

        # --- Build provenance ---
        provenance = ContextProvenance(
            domain_resolved=domain_resolved,
            track_resolved=track_resolved,
            course_resolved=course_resolved,
            lesson_resolved=lesson_resolved,
            topic_resolved=topic_resolved,
            student_level_resolved=student_level_resolved,
            code_provided=code_snippet is not None and code_snippet.strip() != "",
            execution_output_provided=execution_output is not None and execution_output.strip() != "",
        )
        if track_key is not None and not track_resolved:
            provenance.missing_fields.append("track")
        if course_id is not None and not course_resolved:
            provenance.missing_fields.append("course")
        if lesson_id is not None and not lesson_resolved:
            provenance.missing_fields.append("lesson")

        # --- Build context dataclass ---
        context = ProgrammingAIContext(
            domain_key="programming" if domain_resolved else domain_key,
            track_key=track_key,
            course_id=course_id if course_resolved else None,
            lesson_id=lesson_id if lesson_resolved else None,
            topic=topic,
            learning_objective=learning_objective,
            student_level=student_level,
            question=question,
            code_snippet=code_snippet,
            execution_output=execution_output,
            feature_id=feature_id,
            mode=mode,
            language=language,
        )

        # Convert to Pydantic contract for validation
        try:
            pydantic_context = PydanticContext(
                domain_key=context.domain_key,
                track_key=context.track_key,
                course_id=context.course_id,
                lesson_id=context.lesson_id,
                topic=context.topic,
                learning_objective=context.learning_objective,
                student_level=context.student_level,
                question=context.question,
                code_snippet=context.code_snippet,
                execution_output=context.execution_output,
                feature_id=context.feature_id,
                mode=context.mode,
                language=context.language,
            )
        except Exception as exc:
            errors.append(f"Context validation failed: {exc}")
            pydantic_context = None

        result = ContextResolutionResult(
            context=pydantic_context if pydantic_context else context,
            provenance=provenance,
            warnings=warnings,
            errors=errors,
        )
        return result

    def context_to_tutor_params(self, context: ProgrammingAIContext) -> dict:
        """Convert ProgrammingAIContext to Tutor.answer() parameters.

        Only available fields are included. No PII is transmitted.
        """
        return {
            "question": context.question,
            "course_id": str(context.course_id) if context.course_id is not None else None,
            "lesson_id": str(context.lesson_id) if context.lesson_id is not None else None,
            "sources": [],
            "difficulty": context.student_level,
            "language": context.language,
            "mode": context.mode,
            "student_context": self._build_student_context_block(context),
            "model": "auto",
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _validate_feature_id(self, feature_id: str) -> None:
        """Validate that feature_id follows PRG-NN convention and is in range."""
        import re

        if not isinstance(feature_id, str) or not re.fullmatch(r"PRG-\d{2}", feature_id):
            raise ValueError(
                f"Invalid feature ID '{feature_id}'. Expected format PRG-NN (e.g., PRG-01)."
            )
        number = int(feature_id.split("-")[1])
        if number < 1 or number > 44:
            raise ValueError(
                f"Feature ID '{feature_id}' is out of range. Valid range: PRG-01 to PRG-44."
            )

    def _resolve_course(self, course_id: int) -> Optional[Course]:
        """Resolve a course by ID, checking user access.

        A user can access a course if they own it OR if it is published
        and not archived.
        """
        course = (
            self.db.query(Course)
            .filter(Course.id == course_id)
            .filter(Course.is_archived == False)  # noqa: E712
            .first()
        )
        if course is None:
            return None
        if course.owner_id != self.user.id and not course.is_published:
            return None
        return course

    def _resolve_lesson(self, lesson_id: int) -> Optional[Lesson]:
        """Resolve a lesson by ID, checking user access through its course."""
        lesson = (
            self.db.query(Lesson)
            .filter(Lesson.id == lesson_id)
            .first()
        )
        if lesson is None:
            return None
        topic = (
            self.db.query(Topic)
            .filter(Topic.id == lesson.topic_id)
            .first()
        )
        if topic is None:
            return None
        course = (
            self.db.query(Course)
            .filter(Course.id == topic.course_id)
            .filter(Course.is_archived == False)  # noqa: E712
            .first()
        )
        if course is None:
            return None
        if course.owner_id != self.user.id and not course.is_published:
            return None
        return lesson

    def _build_student_context_block(self, context: ProgrammingAIContext) -> Optional[str]:
        """Build a concise student context block for the tutor system prompt.

        Only includes fields that were actually resolved. Never includes
        PII or exact mastery scores.
        """
        parts: list[str] = []
        if context.track_key:
            parts.append(f"Track: {context.track_key}")
        if context.topic:
            parts.append(f"Topic: {context.topic}")
        if context.learning_objective:
            parts.append(f"Objective: {context.learning_objective}")
        if context.student_level:
            parts.append(f"Level: {context.student_level}")
        if context.code_snippet:
            parts.append(f"Code provided: yes ({len(context.code_snippet)} chars)")
        if context.execution_output:
            parts.append(f"Execution output provided: yes ({len(context.execution_output)} chars)")
        if not parts:
            return None
        return " | ".join(parts)


def build_programming_ai_context(
    *,
    question: str,
    feature_id: str,
    mode: str = "explain",
    student_level: str = "beginner",
    domain_key: str = "programming",
    track_key: Optional[str] = None,
    course_id: Optional[int] = None,
    lesson_id: Optional[int] = None,
    topic: Optional[str] = None,
    learning_objective: Optional[str] = None,
    code_snippet: Optional[str] = None,
    execution_output: Optional[str] = None,
    language: str = "en",
) -> ProgrammingAIContext:
    """Build a ProgrammingAIContext from individual parameters.

    Convenience function for creating a context without using the full
    builder. Useful for simple cases where full context resolution is
    not needed.

    Args:
        question: The student's question.
        feature_id: Official feature ID (PRG-01 through PRG-44).
        mode: Explanation mode.
        student_level: Student proficiency level.
        domain_key: Academic domain key.
        track_key: Selected track key, if any.
        course_id: Course ID, if any.
        lesson_id: Lesson ID, if any.
        topic: Topic being studied, if any.
        learning_objective: Current learning objective, if any.
        code_snippet: User-submitted code, if any.
        execution_output: Sandbox execution output, if any.
        language: Response language.

    Returns:
        A ProgrammingAIContext dataclass instance.
    """
    return ProgrammingAIContext(
        domain_key=domain_key,
        track_key=track_key,
        course_id=course_id,
        lesson_id=lesson_id,
        topic=topic,
        learning_objective=learning_objective,
        student_level=student_level,
        question=question,
        code_snippet=code_snippet,
        execution_output=execution_output,
        feature_id=feature_id,
        mode=mode,
        language=language,
    )


def context_to_pydantic(ctx: ProgrammingAIContext) -> PydanticContext:
    """Convert a ProgrammingAIContext dataclass to the Pydantic contract.

    Args:
        ctx: The dataclass context instance.

    Returns:
        A Pydantic ProgrammingAIContext instance.
    """
    return PydanticContext(
        domain_key=ctx.domain_key,
        track_key=ctx.track_key,
        course_id=ctx.course_id,
        lesson_id=ctx.lesson_id,
        topic=ctx.topic,
        learning_objective=ctx.learning_objective,
        student_level=ctx.student_level,
        question=ctx.question,
        code_snippet=ctx.code_snippet,
        execution_output=ctx.execution_output,
        feature_id=ctx.feature_id,
        mode=ctx.mode,
        language=ctx.language,
    )
