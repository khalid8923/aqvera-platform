"""Programming-specific AI agent profiles.

This package provides Programming-specific AI behavior that integrates
with AQVERA's shared AI infrastructure (ai/tutoring.py, ai/orchestration/).

Components:
- context_builder: ProgrammingContextBuilder resolves domain, track, course,
  lesson, topic, student level, and other context from trusted backend
  sources, producing a ProgrammingAIContext with provenance metadata.
- context_composition: Token-efficient context composition for AI providers.
- security: Security safeguards for untrusted student input.
- explanation: Educational explanation engine with mode-based depth adjustment.
- code_understanding: Code explanation, defect identification, improvement
  suggestions without claiming execution without evidence.
- personalization: Difficulty adjustment, gap detection, prerequisite
  suggestions, progressive hints, exercise recommendations.
- profiles: Interaction type profiles for different programming AI features.

All components delegate to Shared Core orchestration (Orchestrator.generate(),
Tutor.answer()). They do not instantiate provider adapters directly.
"""

import sys
from pathlib import Path

# Ensure the backend directory is on the path so that ``app.*`` imports
# (e.g., app.models.adaptive_learning, app.tools.domains.programming.contracts)
# resolve correctly when this package is imported from the ``ai/`` tree.
_BACKEND_DIR = str(Path(__file__).resolve().parents[3] / "backend")
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from ai.agents.programming.context_builder import (
    ContextBuilderConfig,
    ContextResolutionResult,
    ContextProvenance,
    ProgrammingAIContext,
    ProgrammingContextBuilder,
    build_programming_ai_context,
    context_to_pydantic,
)
from ai.agents.programming.context_composition import (
    ComposedContext,
    compose_context,
    context_block_to_messages,
)
from ai.agents.programming.explanation import explain_programming_concept
from ai.agents.programming.explanation_contract import (
    CodeExample,
    ExplanationError,
    ExplanationResponse,
)
from ai.agents.programming.explanation_engine import (
    ExplanationEngineResult,
    ProgrammingExplanationEngine,
)
from ai.agents.programming.code_understanding import understand_programming_code
from ai.agents.programming.code_understanding_engine import (
    CodeAnalysisEngineResult,
    CodeUnderstandingEngine,
)
from ai.agents.programming.practice_engine import (
    PracticeEngine,
    PracticeEngineResult,
    create_practice_engine,
)
from ai.agents.programming.assessment_engine import (
    AssessmentEngine,
    AssessmentResult,
    create_assessment_engine,
)
from ai.agents.programming.personalization import personalize_for_student
from ai.agents.programming.profiles import (
    PROGRAMMING_INTERACTION_PROFILES,
    InteractionProfile,
    get_profile_for_feature,
)
from ai.agents.programming.security import (
    SecurityError,
    sanitize_for_context,
    separate_trusted_from_untrusted,
    validate_input_sizes,
    detect_sensitive_data,
    has_prompt_injection_indicators,
)
from ai.agents.programming.teaching_strategy import (
    BEGINNER_STRATEGY,
    INTERMEDIATE_STRATEGY,
    ADVANCED_STRATEGY,
    UNKNOWN_STRATEGY,
    select_strategy,
    strategy_system_instruction,
)

__all__ = [
    "ContextBuilderConfig",
    "ContextResolutionResult",
    "ContextProvenance",
    "ProgrammingAIContext",
    "ProgrammingContextBuilder",
    "build_programming_ai_context",
    "context_to_pydantic",
    "ComposedContext",
    "compose_context",
    "context_block_to_messages",
    "explain_programming_concept",
    "CodeExample",
    "ExplanationError",
    "ExplanationResponse",
    "ExplanationEngineResult",
    "ProgrammingExplanationEngine",
    "CodeAnalysisEngineResult",
    "CodeUnderstandingEngine",
    "understand_programming_code",
    "personalize_for_student",
    "PROGRAMMING_INTERACTION_PROFILES",
    "InteractionProfile",
    "get_profile_for_feature",
    "SecurityError",
    "sanitize_for_context",
    "separate_trusted_from_untrusted",
    "validate_input_sizes",
    "detect_sensitive_data",
    "has_prompt_injection_indicators",
    "BEGINNER_STRATEGY",
    "INTERMEDIATE_STRATEGY",
    "ADVANCED_STRATEGY",
    "UNKNOWN_STRATEGY",
    "select_strategy",
    "strategy_system_instruction",
]
