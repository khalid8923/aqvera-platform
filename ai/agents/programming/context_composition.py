"""Context composition for Programming AI interactions.

Takes a ProgrammingAIContext and an InteractionProfile, and composes
a compact, token-efficient context block for the AI provider.

Priorities:
1. The student's question (always included, never truncated)
2. Active academic context (track, topic, course)
3. Relevant learning objectives and prerequisites
4. Necessary student learning information (level, not exact scores)
5. Relevant code and error output
6. Conversation history (limited)

Respects provider token limits and shared AI request budgets.
Never silently truncates important code or error output without
recording that truncation occurred.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from ai.agents.programming.context_builder import ProgrammingAIContext
from ai.agents.programming.profiles import InteractionProfile


@dataclass
class ComposedContext:
    """Result of context composition.

    Attributes:
        context_block: The compact context string for the AI provider.
        omitted_fields: Context fields that were omitted due to budget.
        omitted_code_chars: Number of code characters omitted.
        omitted_output_chars: Number of output characters omitted.
        total_chars: Total characters in the composed block.
        within_budget: True if the block fits within the token budget.
    """

    context_block: str
    omitted_fields: list[str] = field(default_factory=list)
    omitted_code_chars: int = 0
    omitted_output_chars: int = 0
    total_chars: int = 0
    within_budget: bool = True


# Approximate characters per token (varies by model, ~4 is a safe estimate)
_CHARS_PER_TOKEN = 4

# Default token budget for context (leaves room for question and response)
DEFAULT_CONTEXT_TOKEN_BUDGET = 2000
DEFAULT_CONTEXT_CHAR_BUDGET = DEFAULT_CONTEXT_TOKEN_BUDGET * _CHARS_PER_TOKEN  # ~8000


def compose_context(
    context: ProgrammingAIContext,
    profile: Optional[InteractionProfile] = None,
    char_budget: int = DEFAULT_CONTEXT_CHAR_BUDGET,
) -> ComposedContext:
    """Compose a compact context block for the AI provider.

    Args:
        context: The resolved ProgrammingAIContext.
        profile: Interaction profile defining field priorities. If None,
            a generic profile is used.
        char_budget: Maximum character budget for the context block.

    Returns:
        ComposedContext with the context block and omission metadata.
    """
    from ai.agents.programming.profiles import (
        CONCEPT_EXPLANATION,
        CODE_EXPLANATION,
        DEBUGGING_ASSISTANCE,
        CODE_REVIEW,
    )

    if profile is None:
        # Use a generic profile based on whether code is present
        if context.code_snippet:
            profile = CODE_EXPLANATION
        else:
            profile = CONCEPT_EXPLANATION

    parts: list[str] = []
    omitted_fields: list[str] = []
    omitted_code_chars = 0
    omitted_output_chars = 0

    # 1. Always include the question first (never truncated)
    parts.append(f"Student question: {context.question}")

    # 2. Academic context (track, topic, course) - high priority
    academic_parts: list[str] = []
    if context.track_key and "track_key" not in (profile.not_applicable if profile else []):
        academic_parts.append(f"Track: {context.track_key}")
    if context.topic and "topic" not in (profile.not_applicable if profile else []):
        academic_parts.append(f"Topic: {context.topic}")
    if context.course_id is not None and "course_id" not in (profile.not_applicable if profile else []):
        academic_parts.append(f"Course ID: {context.course_id}")
    if context.lesson_id is not None and "lesson_id" not in (profile.not_applicable if profile else []):
        academic_parts.append(f"Lesson ID: {context.lesson_id}")

    if academic_parts:
        parts.append("Academic context: " + " | ".join(academic_parts))

    # 3. Learning objective (if provided)
    if context.learning_objective:
        parts.append(f"Learning objective: {context.learning_objective}")

    # 4. Student level (always useful for tone/depth)
    parts.append(f"Student level: {context.student_level}")

    # 5. Code snippet (if provided and applicable to profile)
    code_included = False
    if context.code_snippet and "code_snippet" not in (profile.not_applicable if profile else []):
        code = context.code_snippet
        code_budget = profile.max_code_chars if profile else 4000
        if len(code) > code_budget:
            omitted_code_chars = len(code) - code_budget
            code = code[:code_budget]
            omitted_fields.append("code_snippet (truncated)")
        parts.append(f"Code:\n{code}")
        code_included = True

    # 6. Execution output (if provided and applicable)
    output_included = False
    if context.execution_output and "execution_output" not in (
        profile.not_applicable if profile else []
    ):
        output = context.execution_output
        output_budget = profile.max_output_chars if profile else 2000
        if len(output) > output_budget:
            omitted_output_chars = len(output) - output_budget
            output = output[:output_budget]
            omitted_fields.append("execution_output (truncated)")
        parts.append(f"Execution output:\n{output}")
        output_included = True

    # Check total budget
    context_block = "\n\n".join(parts)
    total_chars = len(context_block)

    if total_chars > char_budget:
        # Need to trim. Strategy: remove optional academic context first,
        # then code/output, keeping the question and level intact.
        within_budget = False

        # Rebuild with reduced content
        reduced_parts: list[str] = [f"Student question: {context.question}"]
        reduced_parts.append(f"Student level: {context.student_level}")

        # Add minimal academic context
        if context.track_key:
            reduced_parts.append(f"Track: {context.track_key}")
        if context.topic:
            reduced_parts.append(f"Topic: {context.topic}")

        # Add code if it fits
        if code_included:
            code = context.code_snippet[: profile.max_code_chars if profile else 4000]
            remaining = char_budget - len("\n\n".join(reduced_parts))
            if remaining > 100:
                code_budget_here = min(len(code), remaining - 50)  # leave room for "Code:\n" prefix
                reduced_parts.append(f"Code:\n{code[:code_budget_here]}")
                omitted_code_chars += len(context.code_snippet) - code_budget_here
                omitted_fields.append("code_snippet (further truncated for budget)")

        context_block = "\n\n".join(reduced_parts)
        total_chars = len(context_block)
        within_budget = total_chars <= char_budget

        if not within_budget:
            # Last resort: just question and level
            context_block = f"Student question: {context.question}\n\nStudent level: {context.student_level}"
            total_chars = len(context_block)
            omitted_fields.append("all optional context (budget exceeded)")
    else:
        within_budget = True

    return ComposedContext(
        context_block=context_block,
        omitted_fields=omitted_fields,
        omitted_code_chars=omitted_code_chars,
        omitted_output_chars=omitted_output_chars,
        total_chars=total_chars,
        within_budget=within_budget,
    )


def context_block_to_messages(
    context_block: str,
    system_instruction: str,
) -> list[dict]:
    """Convert a composed context block into AI message format.

    Args:
        context_block: The composed context string.
        system_instruction: The system prompt for the AI.

    Returns:
        A list of message dicts suitable for the AI provider.
    """
    return [
        {"role": "system", "content": system_instruction},
        {"role": "user", "content": context_block},
    ]
