"""Pedagogical strategy layer for the Programming explanation engine.

Defines how explanations are adapted to student proficiency levels
(beginner, intermediate, advanced) and to explicit student preferences
for explanation depth. Unknown proficiency is handled honestly without
fabricating a level.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class TeachingStrategy:
    """Describes how an explanation should be adapted for a proficiency level.

    Attributes:
        level: The proficiency level this strategy targets.
        introduce_terminology: Whether to define unfamiliar terms.
        explain_prerequisites: Whether to mention prerequisite concepts.
        use_simple_language: Whether to avoid jargon.
        gradual_complexity: Whether to introduce complexity gradually.
        small_examples_first: Whether to start with small examples.
        implementation_details: Whether to include implementation details.
        edge_cases: Whether to discuss edge cases.
        performance_considerations: Whether to discuss performance.
        compare_approaches: Whether to compare alternative approaches.
        depth_override: Optional explicit depth requested by the student.
    """

    level: str
    introduce_terminology: bool
    explain_prerequisites: bool
    use_simple_language: bool
    gradual_complexity: bool
    small_examples_first: bool
    implementation_details: bool
    edge_cases: bool
    performance_considerations: bool
    compare_approaches: bool
    depth_override: Optional[str] = None


# ---------------------------------------------------------------------------
# Strategy definitions
# ---------------------------------------------------------------------------

BEGINNER_STRATEGY = TeachingStrategy(
    level="beginner",
    introduce_terminology=True,
    explain_prerequisites=True,
    use_simple_language=True,
    gradual_complexity=True,
    small_examples_first=True,
    implementation_details=False,
    edge_cases=False,
    performance_considerations=False,
    compare_approaches=False,
)

INTERMEDIATE_STRATEGY = TeachingStrategy(
    level="intermediate",
    introduce_terminology=True,
    explain_prerequisites=False,
    use_simple_language=False,
    gradual_complexity=True,
    small_examples_first=True,
    implementation_details=True,
    edge_cases=True,
    performance_considerations=False,
    compare_approaches=False,
)

ADVANCED_STRATEGY = TeachingStrategy(
    level="advanced",
    introduce_terminology=False,
    explain_prerequisites=False,
    use_simple_language=False,
    gradual_complexity=False,
    small_examples_first=False,
    implementation_details=True,
    edge_cases=True,
    performance_considerations=True,
    compare_approaches=True,
)


UNKNOWN_STRATEGY = TeachingStrategy(
    level="unknown",
    introduce_terminology=True,
    explain_prerequisites=True,
    use_simple_language=True,
    gradual_complexity=True,
    small_examples_first=True,
    implementation_details=False,
    edge_cases=False,
    performance_considerations=False,
    compare_approaches=False,
)


# ---------------------------------------------------------------------------
# Strategy selector
# ---------------------------------------------------------------------------

_STRATEGY_BY_LEVEL: dict[str, TeachingStrategy] = {
    "beginner": BEGINNER_STRATEGY,
    "intermediate": INTERMEDIATE_STRATEGY,
    "advanced": ADVANCED_STRATEGY,
    "unknown": UNKNOWN_STRATEGY,
}


def select_strategy(
    student_level: str,
    depth_override: Optional[str] = None,
) -> TeachingStrategy:
    """Select the appropriate teaching strategy for a student.

    Args:
        student_level: The student's proficiency level from context
            ("beginner", "intermediate", "advanced", or unknown).
        depth_override: Optional explicit depth requested by the student
            ("shallow", "moderate", "deep", or None).

    Returns:
        A TeachingStrategy instance. If the student level is unknown,
        returns the UNKNOWN_STRATEGY which starts simple and allows
        progressive deepening.
    """
    # Normalize level
    level = student_level.lower().strip() if student_level else "unknown"
    if level not in _STRATEGY_BY_LEVEL:
        level = "unknown"

    strategy = _STRATEGY_BY_LEVEL[level]

    # Apply depth override if provided
    if depth_override:
        depth = depth_override.lower().strip()
        if depth in ("shallow", "beginner"):
            strategy = BEGINNER_STRATEGY
        elif depth in ("moderate", "intermediate"):
            strategy = INTERMEDIATE_STRATEGY
        elif depth in ("deep", "advanced"):
            strategy = ADVANCED_STRATEGY

    return strategy


def strategy_system_instruction(strategy: TeachingStrategy) -> str:
    """Build the pedagogical portion of the system instruction from a strategy.

    Args:
        strategy: The selected TeachingStrategy.

    Returns:
        A system instruction string for the AI provider.
    """
    parts: list[str] = []

    if strategy.introduce_terminology:
        parts.append(
            "Introduce unfamiliar terminology with brief definitions before using it."
        )
    if strategy.explain_prerequisites:
        parts.append(
            "Mention prerequisite concepts when relevant, without assuming "
            "the student already knows them."
        )
    if strategy.use_simple_language:
        parts.append(
            "Use simple, clear language. Avoid unnecessary jargon."
        )
    if strategy.gradual_complexity:
        parts.append(
            "Introduce complexity gradually, starting with the simplest case."
        )
    if strategy.small_examples_first:
        parts.append(
            "Provide small, concrete examples before larger ones."
        )
    if strategy.implementation_details:
        parts.append(
            "Include implementation details relevant to the concept."
        )
    if strategy.edge_cases:
        parts.append(
            "Discuss edge cases and potential pitfalls."
        )
    if strategy.performance_considerations:
        parts.append(
            "Address performance implications and trade-offs."
        )
    if strategy.compare_approaches:
        parts.append(
            "Compare alternative approaches and explain when each is appropriate."
        )

    if not parts:
        parts.append(
            "Provide a clear, accurate explanation appropriate to the student's level."
        )

    return " ".join(parts)


def strategy_depth_description(strategy: TeachingStrategy) -> str:
    """Return a human-readable description of the strategy depth."""
    if strategy.level == "beginner":
        return "beginner-friendly, simple language with terminology introduced"
    if strategy.level == "intermediate":
        return "intermediate level with implementation details and edge cases"
    if strategy.level == "advanced":
        return "advanced level with performance considerations and approach comparisons"
    return "unknown proficiency, starting simple and allowing progressive deepening"
