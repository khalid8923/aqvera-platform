"""Code Understanding & Debugging Engine for the Programming domain.

Provides a reusable, production-quality code analysis capability that
integrates with AQVERA's shared AI infrastructure through the Programming
module's context integration layer (TASK 04/40) and Educational Explanation
Engine (TASK 05/40).

The engine:
1. Receives a code analysis request with student-submitted code and context.
2. Validates input sizes and checks for unsafe content via security layer.
3. Resolves available academic/student context via ProgrammingContextBuilder.
4. Determines the requested analysis intent (explain, debug, review, etc.).
5. Prepares a structured code-analysis request.
6. Submits it through the existing shared AI orchestrator.
7. Validates and normalizes the response into CodeAnalysisResponse.
8. Returns a structured result compatible with existing feature contracts.

The engine does NOT execute student code. It performs static analysis only.
When actual execution is needed to verify behavior, it states that limitation
explicitly.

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
from app.tools.domains.programming.code_analysis_contract import (
    ANALYSIS_INTENT_ANALYZE_ALGORITHM,
    ANALYSIS_INTENT_DEBUG_CODE,
    ANALYSIS_INTENT_EXPLAIN_CODE,
    ANALYSIS_INTENT_FIND_LOGIC_ERROR,
    ANALYSIS_INTENT_FIND_RUNTIME_ERROR,
    ANALYSIS_INTENT_FIND_SYNTAX_ERROR,
    ANALYSIS_INTENT_REVIEW_CODE,
    CodeAnalysisError,
    CodeAnalysisRequest,
    CodeAnalysisResponse,
    CodeLocation,
    ConfirmedFinding,
    ERROR_CATEGORY_ENVIRONMENT,
    ERROR_CATEGORY_LOGIC,
    ERROR_CATEGORY_RUNTIME,
    ERROR_CATEGORY_SYNTAX,
    ERROR_CATEGORY_UNCLASSIFIED,
    VALID_ANALYSIS_INTENTS,
)
from ai.agents.programming.explanation_engine import ProgrammingExplanationEngine
from ai.agents.programming.profiles import (
    DEBUGGING_ASSISTANCE,
    CODE_REVIEW,
    InteractionProfile,
    get_profile_for_feature,
)
from ai.agents.programming.security import (
    SecurityError,
    sanitize_for_context,
    validate_input_sizes,
)


@dataclass
class CodeAnalysisEngineResult:
    """Result from the code understanding engine.

    Attributes:
        response: Structured CodeAnalysisResponse if successful.
        error: CodeAnalysisError if generation failed.
        context_result: The ContextResolutionResult from context building.
        composed_context: The ComposedContext sent to the AI provider.
    """

    response: Optional[CodeAnalysisResponse] = None
    error: Optional[CodeAnalysisError] = None
    context_result: Optional[ContextResolutionResult] = None
    composed_context: Optional[str] = None

    @property
    def is_success(self) -> bool:
        return self.response is not None and self.error is None


class CodeUnderstandingEngine:
    """Code understanding & debugging engine for Programming features.

    Coordinates code analysis behavior using the student's code submission,
    available context, analysis intent, and the shared AI orchestration service.

    Args:
        orchestrator: Shared Core Orchestrator instance for AI generation.
        explanation_engine: Optional ProgrammingExplanationEngine for
            generating educational explanations alongside analysis.
    """

    def __init__(
        self,
        orchestrator,
        explanation_engine=None,
    ) -> None:
        self.orchestrator = orchestrator
        self.explanation_engine = explanation_engine

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def analyze_code(
        self,
        *,
        code: str,
        language: str = "python",
        language_version: Optional[str] = None,
        framework: Optional[str] = None,
        file_name: Optional[str] = None,
        imports: Optional[list[str]] = None,
        error_message: Optional[str] = None,
        execution_output: Optional[str] = None,
        analysis_intent: str = "EXPLAIN_CODE",
        domain_key: str = "programming",
        track_key: Optional[str] = None,
        course_id: Optional[int] = None,
        lesson_id: Optional[int] = None,
        topic: Optional[str] = None,
        learning_objective: Optional[str] = None,
        student_level: Optional[str] = None,
        db_session=None,
        current_user=None,
    ) -> CodeAnalysisEngineResult:
        """Analyze Programming code using shared AI orchestration.

        This is the main entry point. It validates input, resolves context,
        selects analysis strategy, composes the AI request, submits through
        shared orchestration, and normalizes the response.

        Args:
            code: Student-submitted source code (required).
            language: Programming language of the code.
            language_version: Language version when known.
            framework: Framework or runtime when relevant.
            file_name: Original file name when supplied.
            imports: Relevant imports or dependencies.
            error_message: Student-provided error message, if any.
            execution_output: Sandbox execution output, if any.
            analysis_intent: Type of analysis requested.
            domain_key: Academic domain key (must be "programming").
            track_key: Selected track key, if any.
            course_id: Course ID, if in course context.
            lesson_id: Lesson ID, if in lesson context.
            topic: Topic being studied, if any.
            learning_objective: Current learning objective, if any.
            student_level: Student proficiency level override, if any.
            db_session: Database session for context resolution.
            current_user: Current authenticated user for context resolution.

        Returns:
            CodeAnalysisEngineResult with structured response or error.
        """
        result = CodeAnalysisEngineResult()

        # --- Step 1: Validate and sanitize input ---
        try:
            sanitized = sanitize_for_context(
                question=error_message or "",
                code_snippet=code,
                execution_output=execution_output,
            )
        except SecurityError as exc:
            result.error = CodeAnalysisError(
                code="input_rejected",
                message=str(exc),
                recoverable=False,
            )
            return result

        if sanitized["rejected"]:
            result.error = CodeAnalysisError(
                code="input_rejected",
                message="; ".join(sanitized["security_warnings"]),
                recoverable=False,
            )
            return result

        code = sanitized["code_snippet"] or code
        error_message = sanitized["question"] or error_message or "Analyze this code"
        execution_output = sanitized["execution_output"]

        # --- Step 2: Resolve context via TASK 04 context builder ---
        try:
            builder = ProgrammingContextBuilder(db_session, current_user)
            context_result = builder.build_context(
                question=error_message or "Analyze this code",
                feature_id="PRG-01",  # Default to Code Explainer feature
                mode="explain",
                domain_key=domain_key,
                track_key=track_key,
                course_id=course_id,
                lesson_id=lesson_id,
                topic=topic,
                learning_objective=learning_objective,
                code_snippet=code,
                execution_output=execution_output,
                language=language,
            )
        except Exception as exc:
            result.error = CodeAnalysisError(
                code="context_resolution_failed",
                message=f"Failed to resolve context: {exc}",
                recoverable=True,
            )
            return result

        result.context_result = context_result

        if not context_result.is_valid:
            result.error = CodeAnalysisError(
                code="invalid_context",
                message="; ".join(context_result.errors),
                recoverable=True,
            )
            return result

        pydantic_context = context_result.context

        # --- Step 3: Select analysis profile ---
        profile = get_profile_for_feature("PRG-01")  # Default to Code Explainer profile
        # Override based on analysis intent
        if analysis_intent == ANALYSIS_INTENT_DEBUG_CODE:
            profile = DEBUGGING_ASSISTANCE
        elif analysis_intent == ANALYSIS_INTENT_REVIEW_CODE:
            profile = CODE_REVIEW
        elif analysis_intent == ANALYSIS_INTENT_ANALYZE_ALGORITHM:
            # Use DEBUGGING_ASSISTANCE as closest match for algorithm analysis
            profile = DEBUGGING_ASSISTANCE

        # --- Step 4: Compose context for the AI provider ---
        # Convert Pydantic context back to builder dataclass for composition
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
            question=error_message,
            code_snippet=sanitized["code_snippet"],
            execution_output=sanitized["execution_output"],
            feature_id=pydantic_context.feature_id,
            mode=pydantic_context.mode,
            language=language,
        )
        composed = compose_context(builder_context, profile)
        result.composed_context = composed.context_block

        # --- Step 5: Build system instruction for code analysis ---
        system_prompt = self._build_system_prompt(
            language=language,
            language_version=language_version,
            framework=framework,
            file_name=file_name,
            imports=imports,
            analysis_intent=analysis_intent,
            student_level=student_level or pydantic_context.student_level,
            profile=profile,
        )

        # --- Step 6: Submit through shared AI orchestration ---
        messages: list[Message] = [
            Message(role="system", content=system_prompt),
            Message(role="user", content=composed.context_block),
        ]

        try:
            response: AIResponse = await self.orchestrator.generate(
                task_type=TaskType.TUTOR_EXPLANATION,
                messages=messages,
                model="auto",
                temperature=0.2,  # Lower temperature for more deterministic analysis
                max_tokens=2048,
            )
        except Exception as exc:
            result.error = CodeAnalysisError(
                code="orchestration_failed",
                message=f"AI orchestration failed: {exc}",
                recoverable=True,
            )
            return result

        # --- Step 7: Handle provider errors ---
        if response.error is not None or not response.content:
            result.error = CodeAnalysisError(
                code="provider_error",
                message=(
                    str(response.error)
                    if response.error is not None
                    else "The configured provider returned an empty answer."
                ),
                recoverable=True,
            )
            return result

        # --- Step 8: Normalize response into CodeAnalysisResponse ---
        normalized = self._normalize_response(
            response.content,
            pydantic_context,
            analysis_intent,
            code_executed=execution_output is not None,
            context_result=context_result,
        )
        result.response = normalized
        return result

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_system_prompt(
        self,
        language: str,
        language_version: Optional[str],
        framework: Optional[str],
        file_name: Optional[str],
        imports: Optional[list[str]],
        analysis_intent: str,
        student_level: str,
        profile: InteractionProfile,
    ) -> str:
        """Build the system instruction for code analysis.

        Args:
            language: Programming language.
            language_version: Language version when known.
            framework: Framework or runtime when relevant.
            file_name: Original file name when supplied.
            imports: Relevant imports or dependencies.
            analysis_intent: Type of analysis requested.
            student_level: Student proficiency level.
            profile: Interaction profile for this interaction type.

        Returns:
            A system instruction string for the AI provider.
        """
        parts: list[str] = []

        parts.append(
            "You are AQVERA's Programming code understanding and debugging assistant. "
            "Analyze the submitted code carefully and provide educational, accurate feedback."
        )

        parts.append(f"\nProgramming Language: {language}")
        if language_version:
            parts.append(f"Language Version: {language_version}")
        if framework:
            parts.append(f"Framework/Runtime: {framework}")
        if file_name:
            parts.append(f"File Name: {file_name}")
        if imports:
            parts.append(f"Imports/Dependencies: {', '.join(imports)}")

        parts.append(f"\nAnalysis Intent: {analysis_intent}")
        parts.append(f"Student Level: {student_level}")

        # Intent-specific instructions
        intent_instructions = {
            "EXPLAIN_CODE": (
                "Explain what the code does, its overall purpose, and how "
                "its important operations work. Identify key variables, "
                "functions, classes, control flow, and data flow."
            ),
            "FIND_SYNTAX_ERROR": (
                "Identify syntax errors in the code. Explain what each error "
                "means and suggest a corrected version. Do not guarantee "
                "correctness without testing."
            ),
            "FIND_RUNTIME_ERROR": (
                "Identify potential runtime errors based on static analysis. "
                "Consider null references, index errors, type errors, division "
                "by zero, and unhandled exceptions. Distinguish confirmed "
                "issues from possible issues."
            ),
            "FIND_LOGIC_ERROR": (
                "Identify logical errors in the code. Explain why the program "
                "may produce unintended results. Consider incorrect conditions, "
                "off-by-one mistakes, wrong calculations, and incorrect loop "
                "behavior."
            ),
            "DEBUG_CODE": (
                "Debug the code. Identify the root cause of the problem, "
                "explain why it occurs, and propose the smallest relevant "
                "correction. Keep confirmed findings separate from hypotheses."
            ),
            "REVIEW_CODE": (
                "Review the code for correctness, readability, naming, "
                "organization, duplication, error handling, and unnecessary "
                "complexity. Separate actual defects from style suggestions "
                "and optional refactoring opportunities."
            ),
            "SUGGEST_IMPROVEMENT": (
                "Suggest improvements to the code. Explain trade-offs of "
                "each suggestion. Do not rewrite code without explaining why."
            ),
            "TRACE_EXECUTION": (
                "Trace the execution of the code step by step. Show variable "
                "values, conditional branch selection, loop iterations, and "
                "function calls. State when actual execution would be needed "
                "to verify behavior."
            ),
            "ANALYZE_ALGORITHM": (
                "Analyze the algorithm. Explain its purpose, input/output, "
                "main operations, control flow, data structures, and time/space "
                "complexity. Distinguish best-case, average-case, and worst-case "
                "behavior where justified. Do not invent Big-O values."
            ),
        }
        parts.append(f"\n{intent_instructions.get(analysis_intent, intent_instructions['EXPLAIN_CODE'])}")

        # Educational guidance based on student level
        level_guidance = {
            "beginner": (
                "Use simple language, avoid jargon, explain fundamental "
                "concepts first, and provide small examples before larger ones."
            ),
            "intermediate": (
                "Use standard technical terminology, include implementation "
                "details, highlight common errors and misconceptions, and "
                "discuss edge cases."
            ),
            "advanced": (
                "Use precise technical terminology, explain internal mechanisms, "
                "compare approaches and trade-offs, address edge cases and "
                "performance implications, and avoid repeating elementary "
                "explanations unnecessarily."
            ),
        }
        parts.append(f"\nStudent Level Guidance: {level_guidance.get(student_level, level_guidance['beginner'])}")

        # Safety rules
        parts.append(
            "\nSafety Rules: Do not claim code was executed unless sandbox "
            "execution output is explicitly provided. Distinguish AI reasoning "
            "('this code would do X') from sandbox results ('this code produced X'). "
            "Do not invent Big-O values or complexity metrics without reasoning. "
            "Do not suggest code that deletes files, accesses network, or performs "
            "destructive operations. Clearly state assumptions when information "
            "is missing."
        )

        return "\n".join(parts)

    def _normalize_response(
        self,
        raw_content: str,
        context: ProgrammingAIContext,
        analysis_intent: str,
        code_executed: bool,
        context_result: ContextResolutionResult,
    ) -> CodeAnalysisResponse:
        """Normalize raw AI output into a structured CodeAnalysisResponse.

        The AI may return free-form text; this method extracts structured
        fields where possible and falls back to placing all content in
        analysis_summary.
        """
        content = raw_content.strip()

        import re

        # Extract code blocks
        code_block_pattern = re.compile(r"```(\w+)?\n(.*?)\n```", re.DOTALL)
        code_blocks = code_block_pattern.findall(content)
        corrected_code = None
        for lang, code in code_blocks:
            if lang and lang.lower() in ("python", "javascript", "java", "cpp", "c", "go", "rust"):
                corrected_code = code.strip()
                break

        # Remove code blocks from main content for section parsing
        content_without_code = code_block_pattern.sub("", content)

        # Simple heuristic parsing
        analysis_summary = content_without_code.strip() or content.strip()
        error_category = None
        severity = None
        confidence = None
        confirmed_findings: list[ConfirmedFinding] = []
        potential_issues: list[PotentialIssue] = []
        explanation = None
        suggested_correction = None
        assumptions: list[str] = []
        execution_limitation = None
        learning_takeaway = None
        follow_up_required = None

        # Try to detect error category from content
        lower = content.lower()
        if "syntax error" in lower or "syntax" in lower:
            error_category = ERROR_CATEGORY_SYNTAX
        elif "runtime error" in lower or "runtime" in lower:
            error_category = ERROR_CATEGORY_RUNTIME
        elif "logic error" in lower or "logic" in lower:
            error_category = ERROR_CATEGORY_LOGIC
        elif "environment" in lower or "dependency" in lower:
            error_category = ERROR_CATEGORY_ENVIRONMENT
        else:
            error_category = ERROR_CATEGORY_UNCLASSIFIED

        # Detect severity keywords
        if "critical" in lower or "severe" in lower:
            severity = "critical"
        elif "high" in lower:
            severity = "high"
        elif "medium" in lower or "moderate" in lower:
            severity = "medium"
        elif "low" in lower or "minor" in lower:
            severity = "low"

        # Detect confidence keywords
        if "high confidence" in lower or "certain" in lower:
            confidence = "high"
        elif "medium confidence" in lower or "likely" in lower:
            confidence = "medium"
        elif "low confidence" in lower or "uncertain" in lower or "possibly" in lower:
            confidence = "low"

        # Extract corrected code from content if present as text
        if "corrected code:" in lower or "correction:" in lower:
            # Try to extract code after correction marker
            pass  # corrected_code already set from code blocks if available

        # Determine execution limitation
        if not code_executed:
            execution_limitation = (
                "Actual code execution was not performed. Behavior described "
                "is based on static analysis only. For definitive results, "
                "run the code in an authorized execution environment."
            )

        # Build provenance note
        prov_score = context_result.provenance.completeness_score
        provenance_note = (
            f"Context completeness: {prov_score:.0%}. "
            f"Missing: {', '.join(context_result.provenance.missing_fields) if context_result.provenance.missing_fields else 'none'}."
        )

        # Evidence type based on context completeness
        if prov_score >= 0.8:
            evidence_type = "external"
        elif prov_score >= 0.5:
            evidence_type = "inference"
        else:
            evidence_type = "uncertain"

        return CodeAnalysisResponse(
            analysis_summary=analysis_summary,
            detected_language=context.language,
            error_category=error_category,
            severity=severity,
            confidence=confidence,
            confirmed_findings=confirmed_findings,
            potential_issues=potential_issues,
            explanation=explanation,
            suggested_correction=suggested_correction,
            corrected_code=corrected_code,
            assumptions=assumptions,
            execution_limitation=execution_limitation,
            learning_takeaway=learning_takeaway,
            follow_up_required=follow_up_required,
            analysis_intent=analysis_intent,
            student_level=context.student_level,
            feature_id=context.feature_id,
            evidence_type=evidence_type,
            code_executed=code_executed,
            provenance_note=provenance_note,
        )
