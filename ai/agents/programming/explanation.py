"""Educational explanation engine for the Programming domain.

Provides mode-based explanation depth adjustment for Programming concepts.
Delegates to Shared Core orchestration (Orchestrator.generate()) for
actual AI generation. Does not instantiate provider adapters.

Explanation modes:
- explain: Clear concept explanation
- step_by_step: Numbered, easy-to-follow steps
- simplify: Simple language, avoid jargon
- examples: Concrete, practical examples
- socratic: Guide with questions, not answers
- review: Review understanding, correct errors
- problem: Solve step by step, show work
- misconception: Identify and correct misconceptions
- summary: Concise key points
- practice: Generate practice questions
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ai import AIResponse, Message, TaskType
from ai.orchestration import Orchestrator

from ai.agents.programming.context_builder import ProgrammingAIContext


MODE_INSTRUCTIONS: dict[str, str] = {
    "explain": "Explain the concept clearly and concisely.",
    "step_by_step": "Break the answer into numbered, easy-to-follow steps.",
    "simplify": "Use simple language and avoid jargon; explain as if to a beginner.",
    "examples": "Include concrete, practical code examples to illustrate the concept.",
    "socratic": "Guide the student by asking thoughtful questions rather than giving direct answers.",
    "review": "Review the student's understanding and point out what is correct and what needs correction.",
    "problem": "Solve the problem step by step, showing the work and reasoning.",
    "misconception": "Identify likely misconceptions and correct them with clear explanations.",
    "summary": "Summarize the key points concisely.",
    "practice": "Generate practice questions for the student to work through.",
}

DIFFICULTY_GUIDANCE: dict[str, str] = {
    "beginner": "Use simple language, avoid jargon, and explain fundamental concepts first.",
    "intermediate": "Use standard technical terminology and include implementation details.",
    "advanced": "Include edge cases, performance considerations, and advanced patterns.",
}


@dataclass
class ExplanationResult:
    content: str
    mode: str
    student_level: str
    feature_id: str
    evidence_type: str = "external"  # "source" | "external" | "inference" | "uncertain"


def explain_programming_concept(
    orchestrator: Orchestrator,
    context: ProgrammingAIContext,
) -> ExplanationResult:
    """Generate a Programming concept explanation using shared AI orchestration.

    The explanation is adjusted for the student's level and uses the
    requested mode. No academic sources are claimed unless provided.

    Args:
        orchestrator: Shared Core Orchestrator instance.
        context: ProgrammingAIContext with all relevant context fields.

    Returns:
        ExplanationResult with the generated explanation text and metadata.

    Raises:
        ValueError: If the mode is not supported.
    """
    if context.mode not in MODE_INSTRUCTIONS:
        raise ValueError(f"Unsupported explanation mode: {context.mode}")

    mode_instruction = MODE_INSTRUCTIONS[context.mode]
    difficulty_guidance = DIFFICULTY_GUIDANCE.get(
        context.student_level, DIFFICULTY_GUIDANCE["beginner"]
    )

    system_prompt = (
        "You are AQVERA's Programming academic tutor. "
        f"{mode_instruction} "
        f"{difficulty_guidance} "
        "Answer at the student's difficulty level. "
        "Do not invent facts, sources, or citations. "
        "Clearly distinguish AI-generated examples from sourced information. "
        "If evidence is insufficient, say so explicitly. "
        "Do not claim code was executed unless sandbox output is provided."
    )

    context_parts = [
        f"Domain: {context.domain_key}",
        f"Question: {context.question}",
        f"Difficulty: {context.student_level}",
        f"Mode: {context.mode}",
        f"Language: {context.language}",
    ]

    if context.track_key:
        context_parts.append(f"Track: {context.track_key}")
    if context.course_id is not None:
        context_parts.append(f"Course ID: {context.course_id}")
    if context.lesson_id is not None:
        context_parts.append(f"Lesson ID: {context.lesson_id}")
    if context.topic:
        context_parts.append(f"Topic: {context.topic}")
    if context.learning_objective:
        context_parts.append(f"Learning Objective: {context.learning_objective}")
    if context.code_snippet:
        context_parts.append(f"Code:\n{context.code_snippet}")
    if context.execution_output:
        context_parts.append(f"Execution Output:\n{context.execution_output}")
    if context.feature_id:
        context_parts.append(f"Feature: {context.feature_id}")

    user_content = "\n".join(context_parts)

    messages: list[Message] = [
        Message(role="system", content=system_prompt),
        Message(role="user", content=user_content),
    ]

    response: AIResponse = orchestrator.generate(
        task_type=TaskType.TUTOR_EXPLANATION,
        messages=messages,
        model="auto",
        temperature=0.3,
        max_tokens=1024,
    )

    if response.error is not None or not response.content:
        return ExplanationResult(
            content=(
                response.error.message
                if response.error is not None
                else "The configured provider returned an empty answer."
            ),
            mode=context.mode,
            student_level=context.student_level,
            feature_id=context.feature_id,
            evidence_type="uncertain",
        )

    return ExplanationResult(
        content=response.content,
        mode=context.mode,
        student_level=context.student_level,
        feature_id=context.feature_id,
        evidence_type="external",
    )
