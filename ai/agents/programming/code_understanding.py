"""Code understanding engine for the Programming domain.

Handles code explanation, defect identification, and improvement suggestions.
Distinguishes between explaining code, identifying defects, suggesting
improvements, and rewriting code.

The AI must not claim that code was executed when it was not actually
executed. Sandbox execution results are clearly distinguished from AI
reasoning.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ai import AIResponse, Message, TaskType
from ai.orchestration import Orchestrator

from ai.agents.programming.context_builder import ProgrammingAIContext


@dataclass
class CodeUnderstandingResult:
    content: str
    operation: str  # "explain" | "identify_defects" | "suggest_improvements"
    student_level: str
    feature_id: str
    code_executed: bool = False
    evidence_type: str = "external"


def understand_programming_code(
    orchestrator: Orchestrator,
    context: ProgrammingAIContext,
    operation: str = "explain",
) -> CodeUnderstandingResult:
    """Analyze Programming code using shared AI orchestration.

    Supported operations:
    - "explain": Line-by-line explanation of what the code does.
    - "identify_defects": Point out likely bugs, syntax issues, logic errors.
    - "suggest_improvements": Refactoring ideas, best practices.

    The AI does not claim code was executed unless execution_output is
    provided in the context (from a sandbox run).

    Args:
        orchestrator: Shared Core Orchestrator instance.
        context: ProgrammingAIContext with code_snippet and optional
            execution_output.
        operation: Type of code understanding to perform.

    Returns:
        CodeUnderstandingResult with the analysis and metadata.
    """
    valid_operations = {"explain", "identify_defects", "suggest_improvements"}
    if operation not in valid_operations:
        raise ValueError(f"Unsupported operation: {operation}")

    operation_instructions = {
        "explain": (
            "Explain the code line by line. Describe the purpose of each "
            "block, the control flow, and the expected output. Do not claim "
            "the code was executed unless sandbox output is provided."
        ),
        "identify_defects": (
            "Identify likely bugs, syntax errors, logic issues, and "
            "potential problems in the code. For each issue, explain why "
            "it's a problem and suggest a fix. Do not guarantee correctness "
            "without testing."
        ),
        "suggest_improvements": (
            "Suggest refactoring ideas, best practices, and improvements "
            "for the code. Explain the trade-offs of each suggestion. "
            "Do not rewrite the code without explaining why."
        ),
    }

    instruction = operation_instructions[operation]
    difficulty_guidance = _difficulty_guidance(context.student_level)

    system_prompt = (
        "You are AQVERA's Programming code understanding assistant. "
        f"{instruction} "
        f"{difficulty_guidance} "
        "Use standard Programming terminology. "
        "Do not claim code was executed unless sandbox execution output "
        "is explicitly provided in the context. "
        "Distinguish between AI reasoning ('this code would do X') and "
        "sandbox results ('this code produced X')."
    )

    context_parts = [
        f"Operation: {operation}",
        f"Code:\n{context.code_snippet or '<no code provided>'}",
        f"Difficulty: {context.student_level}",
        f"Language: {context.language}",
    ]

    if context.execution_output:
        context_parts.append(
            f"Sandbox Execution Output (actual execution result):\n"
            f"{context.execution_output}"
        )
    if context.feature_id:
        context_parts.append(f"Feature: {context.feature_id}")

    messages: list[Message] = [
        Message(role="system", content=system_prompt),
        Message(role="user", content="\n".join(context_parts)),
    ]

    response: AIResponse = orchestrator.generate(
        task_type=TaskType.TUTOR_EXPLANATION,
        messages=messages,
        model="auto",
        temperature=0.3,
        max_tokens=1024,
    )

    if response.error is not None or not response.content:
        return CodeUnderstandingResult(
            content=(
                response.error.message
                if response.error is not None
                else "The configured provider returned an empty answer."
            ),
            operation=operation,
            student_level=context.student_level,
            feature_id=context.feature_id,
            code_executed=False,
            evidence_type="uncertain",
        )

    return CodeUnderstandingResult(
        content=response.content,
        operation=operation,
        student_level=context.student_level,
        feature_id=context.feature_id,
        code_executed=context.execution_output is not None,
        evidence_type="external",
    )


def _difficulty_guidance(level: str) -> str:
    return {
        "beginner": "Use simple language, avoid jargon, explain fundamentals first.",
        "intermediate": "Use standard technical terminology, include implementation details.",
        "advanced": "Include edge cases, performance considerations, advanced patterns.",
    }.get(level, _difficulty_guidance("beginner"))
