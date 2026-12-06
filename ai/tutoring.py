"""AI Tutor: course-aware, lesson-aware, source-grounded conversations.

Distinguishes:
- Evidence from uploaded materials (source-grounded).
- External knowledge.
- Reasoned inference.
- Uncertainty.

Never fabricates page citations. Clearly indicates when materials do not
contain the answer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from ai import AIError, AIResponse, Message, TaskType
from ai.orchestration import Orchestrator


class TutorUnavailableError(Exception):
    """Raised when no live provider can produce a tutor answer."""

    def __init__(self, message: str, error: AIError | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.error = error


@dataclass
class SourceReference:
    document_id: str
    document_title: str
    section: Optional[str] = None
    page: Optional[int] = None
    slide: Optional[int] = None
    excerpt: Optional[str] = None


@dataclass
class TutorTurn:
    role: str  # "user" | "assistant"
    content: str
    sources: list[SourceReference] = field(default_factory=list)
    evidence_type: str = "external"  # "source" | "external" | "inference" | "uncertain"


class Tutor:
    """Course-aware, lesson-aware AI tutor."""

    def __init__(self, orchestrator: Orchestrator) -> None:
        self.orchestrator = orchestrator
        self.last_response: AIResponse | None = None

    async def answer(
        self,
        question: str,
        course_id: str | None,
        lesson_id: str | None,
        sources: list[SourceReference],
        user_id: str | None = None,
        difficulty: str = "intermediate",
        language: str = "en",
        conversation_history: list[Message] | None = None,
        student_context: str | None = None,
        model: str = "auto",
        mode: str = "explain",
    ) -> tuple[str, list[SourceReference], str]:
        """Answer a student question.

        Returns (answer_text, sources_used, evidence_type).

        evidence_type is one of: "source", "external", "inference", "uncertain".
        """
        mode_instructions = {
            "explain": "Explain the concept clearly.",
            "step_by_step": "Break the answer into numbered, easy-to-follow steps.",
            "simplify": "Use simple language and avoid jargon; explain as if to a beginner.",
            "examples": "Include concrete, practical examples to illustrate the concept.",
            "socratic": "Guide the student by asking thoughtful questions rather than giving direct answers.",
            "review": "Review the student's understanding and point out what is correct and what needs correction.",
            "problem": "Solve the problem step by step, showing the work and reasoning.",
            "misconception": "Identify likely misconceptions and correct them with clear explanations.",
            "summary": "Summarize the key points concisely.",
            "practice": "Generate practice questions for the student to work through.",
        }
        mode_instruction = mode_instructions.get(mode, mode_instructions["explain"])

        source_block = ""
        if sources:
            lines = []
            for s in sources:
                loc = []
                if s.section:
                    loc.append(f"section {s.section}")
                if s.page is not None:
                    loc.append(f"page {s.page}")
                if s.slide is not None:
                    loc.append(f"slide {s.slide}")
                loc_str = ", ".join(loc) if loc else "source"
                excerpt = (s.excerpt or "").strip()
                if excerpt:
                    lines.append(
                        f"- [{s.document_title} ({loc_str})]: {excerpt}"
                    )
                else:
                    lines.append(f"- [{s.document_title} ({loc_str})]")
            source_block = "\n".join(lines)

        system_prompt = (
            "You are AQVERA's academic tutor. "
            f"{mode_instruction} "
            f"Answer at {difficulty} difficulty in {language}. "
            "Ground your answer in the provided sources when available. "
            "Clearly distinguish: (1) evidence from uploaded sources, "
            "(2) external knowledge, (3) reasoned inference, (4) uncertainty. "
            "Never fabricate page citations. If the sources do not contain "
            "the answer, say so explicitly and offer to answer from external "
            "knowledge with that caveat."
        )
        if student_context:
            system_prompt = f"{system_prompt}\n\n{student_context}"

        messages: list[Message] = [
            Message(role="system", content=system_prompt),
        ]

        # Prepend prior conversation turns so the tutor remembers context.
        if conversation_history:
            messages.extend(conversation_history)

        messages.append(
            Message(
                role="user",
                content=(
                    f"Question: {question}\n"
                    f"Course: {course_id or 'general'}\n"
                    f"Lesson: {lesson_id or 'general'}\n"
                    f"Difficulty: {difficulty}\n"
                    f"Language: {language}\n"
                    f"Mode: {mode}\n"
                    f"Sources:\n{source_block or 'No sources provided.'}"
                ),
            ),
        )

        response = await self.orchestrator.generate(
            task_type=TaskType.TUTOR_EXPLANATION,
            messages=messages,
            model=model,
            user_id=user_id,
            temperature=0.3,
            max_tokens=1024,
        )
        self.last_response = response

        if response.error is not None or not response.content:
            message = (
                response.error.message
                if response.error is not None
                else "The configured provider returned an empty answer."
            )
            raise TutorUnavailableError(message, response.error)

        evidence_type = self._infer_evidence_type(response, bool(sources))
        return response.content, sources, evidence_type

    def _infer_evidence_type(self, response: AIResponse, has_sources: bool) -> str:
        content = (response.content or "").lower()
        if response.error is not None:
            return "uncertain"
        if not has_sources:
            return "external"
        # Heuristic: look for source-attribution language.
        if any(p in content for p in ["according to", "source", "page", "section"]):
            return "source"
        if any(p in content for p in ["i don't know", "not in the sources", "not mentioned"]):
            return "uncertain"
        return "external"
