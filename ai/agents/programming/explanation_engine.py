"""Educational explanation engine for the Programming domain.

Provides a reusable, production-quality explanation capability that
integrates with AQVERA's shared AI infrastructure through the Programming
module's context integration layer (TASK 04/40).

The engine:
1. Receives a feature request with student question and context.
2. Resolves available academic/student context via ProgrammingContextBuilder.
3. Selects an explanation mode and pedagogical strategy.
4. Composes a token-efficient AI request.
5. Submits through shared AI orchestration (Orchestrator.generate()).
6. Validates and normalizes the response.
7. Returns an ExplanationResponse compatible with existing feature contracts.

Does not duplicate the shared AI engine, does not create provider adapters,
and does not execute student code.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ai import AIResponse, Message, TaskType
from ai.orchestration import Orchestrator

from ai.agents.programming.context_builder import (
    ContextResolutionResult,
    ProgrammingAIContext,
    ProgrammingContextBuilder,
    context_to_pydantic,
)
from ai.agents.programming.context_composition import compose_context
from app.tools.domains.programming.contracts import ProgrammingAIContext as PydanticContext
from ai.agents.programming.explanation_contract import (
    CodeExample,
    ExplanationResponse,
    ExplanationError,
)
from ai.agents.programming.profiles import InteractionProfile, get_profile_for_feature
from ai.agents.programming.security import sanitize_for_context
from ai.agents.programming.teaching_strategy import select_strategy, strategy_system_instruction


@dataclass
class ExplanationEngineResult:
    """Result from the explanation engine.

    Attributes:
        response: Structured ExplanationResponse if successful.
        error: ExplanationError if generation failed.
        context_result: The ContextResolutionResult from context building.
        composed_context: The ComposedContext sent to the AI provider.
        strategy: The TeachingStrategy selected.
        profile: The InteractionProfile used.
    """

    response: Optional[ExplanationResponse] = None
    error: Optional[ExplanationError] = None
    context_result: Optional[ContextResolutionResult] = None
    composed_context: Optional[str] = None
    strategy_level: Optional[str] = None
    profile_name: Optional[str] = None

    @property
    def is_success(self) -> bool:
        return self.response is not None and self.error is None


class ProgrammingExplanationEngine:
    """Educational explanation engine for Programming features.

    Coordinates educational explanation behavior using the student's request,
    available context, explanation mode, proficiency information, and the
    shared AI orchestration service.

    Args:
        orchestrator: Shared Core Orchestrator instance for AI generation.
    """

    def __init__(self, orchestrator: Orchestrator) -> None:
        self.orchestrator = orchestrator

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def explain(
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
        student_level: Optional[str] = None,
        depth_override: Optional[str] = None,
        language: str = "en",
        db_session=None,
        current_user=None,
    ) -> ExplanationEngineResult:
        """Generate an educational explanation for a Programming question.

        This is the main entry point. It resolves context, selects strategy,
        composes the AI request, submits through shared orchestration, and
        normalizes the response.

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
            student_level: Student proficiency level override, if any.
            depth_override: Explicit depth request ("shallow", "moderate", "deep").
            language: Response language.
            db_session: Database session for context resolution.
            current_user: Current authenticated user for context resolution.

        Returns:
            ExplanationEngineResult with structured response or error.
        """
        result = ExplanationEngineResult()

        # --- Step 1: Resolve context via TASK 04 context builder ---
        try:
            builder = ProgrammingContextBuilder(db_session, current_user)
            context_result = builder.build_context(
                question=question,
                feature_id=feature_id,
                mode=mode,
                domain_key=domain_key,
                track_key=track_key,
                course_id=course_id,
                lesson_id=lesson_id,
                topic=topic,
                learning_objective=learning_objective,
                code_snippet=code_snippet,
                execution_output=execution_output,
                language=language,
            )
        except Exception as exc:
            result.error = ExplanationError(
                code="context_resolution_failed",
                message=f"Failed to resolve context: {exc}",
                recoverable=True,
            )
            return result

        result.context_result = context_result

        if not context_result.is_valid:
            result.error = ExplanationError(
                code="invalid_context",
                message="; ".join(context_result.errors),
                recoverable=True,
            )
            return result

        pydantic_context: PydanticContext = context_result.context

        # --- Step 2: Select pedagogical strategy ---
        effective_level = student_level or pydantic_context.student_level
        strategy = select_strategy(effective_level, depth_override)

        result.strategy_level = strategy.level
        result.profile_name = get_profile_for_feature(feature_id).name

        # --- Step 3: Get interaction profile ---
        profile = get_profile_for_feature(feature_id)

        # --- Step 4: Sanitize untrusted input ---
        sanitized = sanitize_for_context(
            question=pydantic_context.question,
            code_snippet=pydantic_context.code_snippet,
            execution_output=pydantic_context.execution_output,
        )
        if sanitized["rejected"]:
            result.error = ExplanationError(
                code="input_rejected",
                message="; ".join(sanitized["security_warnings"]),
                recoverable=False,
            )
            return result
        if sanitized["security_warnings"]:
            # Non-fatal warnings are noted but don't block
            pass

        # --- Step 5: Compose context for the AI provider ---
        # Convert dataclass back to the builder's dataclass for composition
        from ai.agents.programming.context_builder import (
            ProgrammingAIContext as BuilderContext,
        )
        builder_context = BuilderContext(
            domain_key=pydantic_context.domain_key,
            track_key=pydantic_context.track_key,
            course_id=pydantic_context.course_id,
            lesson_id=pydantic_context.lesson_id,
            topic=pydantic_context.topic,
            learning_objective=pydantic_context.learning_objective,
            student_level=pydantic_context.student_level,
            question=sanitized["question"],
            code_snippet=sanitized["code_snippet"],
            execution_output=sanitized["execution_output"],
            feature_id=pydantic_context.feature_id,
            mode=pydantic_context.mode,
            language=pydantic_context.language,
        )
        composed = compose_context(builder_context, profile)
        result.composed_context = composed.context_block

        # --- Step 6: Build system instruction from strategy + mode ---
        strategy_instruction = strategy_system_instruction(strategy)
        mode_instructions = {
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
        mode_instruction = mode_instructions.get(
            pydantic_context.mode, mode_instructions["explain"]
        )

        system_prompt = (
            "You are AQVERA's Programming academic tutor. "
            f"{strategy_instruction} "
            f"{mode_instruction} "
            "Answer at the student's difficulty level. "
            "Do not invent facts, sources, or citations. "
            "Clearly distinguish AI-generated examples from sourced information. "
            "If evidence is insufficient, say so explicitly. "
            "Do not claim code was executed unless sandbox output is provided. "
            "Structure your response with a clear main explanation, and use "
            "optional sections for steps, terminology, code examples, "
            "misconceptions, and summary when appropriate."
        )

        # --- Step 7: Submit through shared AI orchestration ---
        messages: list[Message] = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=composed.context_block),
        ]

        try:
            response: AIResponse = await self.orchestrator.generate(
                task_type=TaskType.TUTOR_EXPLANATION,
                messages=messages,
                model="auto",
                temperature=0.3,
                max_tokens=1536,
            )
        except Exception as exc:
            result.error = ExplanationError(
                code="orchestration_failed",
                message=f"AI orchestration failed: {exc}",
                recoverable=True,
            )
            return result

        # --- Step 8: Handle provider errors ---
        if response.error is not None or not response.content:
            result.error = ExplanationError(
                code="provider_error",
                message=(
                    str(response.error)
                    if response.error is not None
                    else "The configured provider returned an empty answer."
                ),
                recoverable=True,
            )
            return result

        # --- Step 9: Normalize response into ExplanationResponse ---
        normalized = self._normalize_response(
            response.content,
            pydantic_context,
            strategy,
            profile,
            context_result.provenance,
        )
        result.response = normalized
        return result

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_response(
        raw_content: str,
        context: PydanticContext,
        strategy,
        profile: InteractionProfile,
        provenance,
    ) -> ExplanationResponse:
        """Normalize raw AI output into a structured ExplanationResponse.

        The AI may return free-form text; this method extracts structured
        fields where possible and falls back to placing all content in
        main_explanation.
        """
        content = raw_content.strip()

        # Try to detect structured sections
        explanation_steps: list[str] = []
        terminology: list[str] = []
        code_examples: list[CodeExample] = []
        misconceptions: list[str] = []
        summary: Optional[str] = None
        follow_up: Optional[str] = None

        # Simple heuristic: look for common section headers
        import re

        # Extract code blocks
        code_block_pattern = re.compile(
            r"```(\w+)?\n(.*?)\n```", re.DOTALL
        )
        for match in code_block_pattern.finditer(content):
            lang = match.group(1) or "python"
            code = match.group(2).strip()
            code_examples.append(
                CodeExample(
                    language=lang,
                    code=code,
                    description="Example code from explanation.",
                    is_executable=False,
                )
            )

        # Remove code blocks from main content for section parsing
        content_without_code = code_block_pattern.sub("", content)

        # Look for section headers
        lines = content_without_code.split("\n")
        current_section = "main"
        main_parts: list[str] = []

        for line in lines:
            stripped = line.strip()
            lower = stripped.lower()

            # Detect section headers
            if any(
                kw in lower
                for kw in ["steps:", "step-by-step", "step 1", "first step"]
            ):
                current_section = "steps"
                continue
            if any(kw in lower for kw in ["terminology:", "key terms:", "key terms"]):
                current_section = "terminology"
                continue
            if any(
                kw in lower for kw in ["misconception:", "common misconceptions"]
            ):
                current_section = "misconceptions"
                continue
            if any(kw in lower for kw in ["summary:", "in summary"]):
                current_section = "summary"
                continue
            if any(
                kw in lower for kw in ["follow-up:", "follow up:", "check understanding"]
            ):
                current_section = "follow_up"
                continue

            if current_section == "main":
                main_parts.append(stripped)
            elif current_section == "steps" and stripped:
                explanation_steps.append(stripped)
            elif current_section == "terminology" and stripped:
                terminology.append(stripped)
            elif current_section == "misconceptions" and stripped:
                misconceptions.append(stripped)
            elif current_section == "summary" and stripped:
                summary = stripped
            elif current_section == "follow_up" and stripped:
                follow_up = stripped

        main_explanation = "\n".join(main_parts).strip() or content.strip()

        # Determine evidence type from provenance
        prov_score = provenance.completeness_score
        if prov_score >= 0.8:
            evidence_type = "external"
        elif prov_score >= 0.5:
            evidence_type = "inference"
        else:
            evidence_type = "uncertain"

        return ExplanationResponse(
            main_explanation=main_explanation,
            explanation_steps=explanation_steps,
            terminology=terminology,
            code_examples=code_examples,
            misconceptions=misconceptions,
            summary=summary,
            follow_up_question=follow_up,
            evidence_type=evidence_type,
            mode=context.mode,
            student_level=context.student_level,
            feature_id=context.feature_id,
            provenance_note=(
                f"Context completeness: {prov_score:.0%}. "
                f"Missing: {', '.join(provenance.missing_fields) if provenance.missing_fields else 'none'}."
            ),
        )
