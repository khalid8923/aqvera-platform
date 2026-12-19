"""Programming AI interaction profiles.

Defines reusable configuration profiles for different programming
interaction types. Each profile specifies which context fields are
required, optional, or not applicable, along with the recommended
explanation mode and depth guidance.

Profiles are based on the Programming Feature Inventory (TASK 01/40):
- PRG-01 Code Explainer
- PRG-06 Refactoring Advisor
- PRG-40 Comprehensive Code Review
- PRG-41 Developer Studio (pilot)

No new AI provider configuration is introduced. Profiles only define
context and behavior requirements that are passed to the shared AI
orchestration layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class InteractionProfile:
    """Profile for a programming AI interaction type.

    Attributes:
        name: Human-readable profile name.
        feature_ids: Official feature IDs that use this profile.
        recommended_mode: Default explanation mode.
        required_context: Context fields that must be present.
        optional_context: Context fields that enhance the response when present.
        not_applicable: Context fields that are not relevant for this interaction.
        max_code_chars: Maximum code snippet length for this interaction.
        max_output_chars: Maximum execution output length.
        system_prompt_override: Optional override for the system prompt.
    """

    name: str
    feature_ids: list[str]
    recommended_mode: str = "explain"
    required_context: list[str] = field(default_factory=list)
    optional_context: list[str] = field(default_factory=list)
    not_applicable: list[str] = field(default_factory=list)
    max_code_chars: int = 4000
    max_output_chars: int = 2000
    system_prompt_override: Optional[str] = None


# ---------------------------------------------------------------------------
# Profile definitions
# ---------------------------------------------------------------------------

CONCEPT_EXPLANATION = InteractionProfile(
    name="Concept Explanation",
    feature_ids=["PRG-01"],
    recommended_mode="explain",
    required_context=["question", "student_level"],
    optional_context=["topic", "learning_objective", "track_key"],
    not_applicable=["execution_output", "course_id", "lesson_id"],
)

CODE_EXPLANATION = InteractionProfile(
    name="Code Explanation",
    feature_ids=[],
    recommended_mode="explain",
    required_context=["question", "code_snippet", "student_level"],
    optional_context=["topic", "track_key", "course_id", "lesson_id"],
    not_applicable=[],
    max_code_chars=6000,
)

DEBUGGING_ASSISTANCE = InteractionProfile(
    name="Debugging Assistance",
    feature_ids=["PRG-01", "PRG-40"],
    recommended_mode="problem",
    required_context=["question", "code_snippet", "student_level"],
    optional_context=["execution_output", "topic", "track_key"],
    not_applicable=[],
    max_code_chars=6000,
    max_output_chars=4000,
)

CODE_REVIEW = InteractionProfile(
    name="Code Review",
    feature_ids=["PRG-06", "PRG-40"],
    recommended_mode="review",
    required_context=["question", "code_snippet", "student_level"],
    optional_context=["topic", "track_key", "course_id"],
    not_applicable=["execution_output"],
    max_code_chars=8000,
)

ALGORITHM_EXPLANATION = InteractionProfile(
    name="Algorithm Explanation",
    feature_ids=["PRG-01"],
    recommended_mode="step_by_step",
    required_context=["question", "student_level"],
    optional_context=["topic", "learning_objective", "track_key"],
    not_applicable=["code_snippet", "execution_output", "course_id", "lesson_id"],
)

EXERCISE_ASSISTANCE = InteractionProfile(
    name="Exercise Assistance",
    feature_ids=[],
    recommended_mode="socratic",
    required_context=["question", "student_level"],
    optional_context=["course_id", "lesson_id", "topic", "learning_objective"],
    not_applicable=["code_snippet", "execution_output"],
)

GUIDED_LEARNING = InteractionProfile(
    name="Guided Learning",
    feature_ids=["PRG-41"],
    recommended_mode="socratic",
    required_context=["question", "student_level"],
    optional_context=["course_id", "lesson_id", "topic", "learning_objective", "track_key"],
    not_applicable=["code_snippet", "execution_output"],
)

TECHNICAL_QA = InteractionProfile(
    name="Technical Q&A",
    feature_ids=[],
    recommended_mode="explain",
    required_context=["question", "student_level"],
    optional_context=["topic", "track_key"],
    not_applicable=["code_snippet", "execution_output", "course_id", "lesson_id"],
)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

_PROFILES: dict[str, InteractionProfile] = {
    "technical_qa": TECHNICAL_QA,
    "guided_learning": GUIDED_LEARNING,
    "exercise_assistance": EXERCISE_ASSISTANCE,
    "algorithm_explanation": ALGORITHM_EXPLANATION,
    "debugging_assistance": DEBUGGING_ASSISTANCE,
    "code_explanation": CODE_EXPLANATION,
    "concept_explanation": CONCEPT_EXPLANATION,
    "code_review": CODE_REVIEW,
}

# Map feature IDs to their primary profile
_FEATURE_TO_PROFILE: dict[str, str] = {}
for profile_key, profile in _PROFILES.items():
    for fid in profile.feature_ids:
        _FEATURE_TO_PROFILE[fid] = profile_key

# Features without a specific profile fall back to technical_qa
_DEFAULT_PROFILE_KEY = "technical_qa"


PROGRAMMING_INTERACTION_PROFILES: dict[str, InteractionProfile] = _PROFILES


def get_profile_for_feature(feature_id: str) -> InteractionProfile:
    """Return the interaction profile for a given feature ID.

    Args:
        feature_id: Official feature ID (PRG-01 through PRG-44).

    Returns:
        The matching InteractionProfile, or the default technical_qa
        profile if no specific mapping exists.
    """
    profile_key = _FEATURE_TO_PROFILE.get(feature_id, _DEFAULT_PROFILE_KEY)
    return _PROFILES[profile_key]


def get_profile_by_name(profile_name: str) -> Optional[InteractionProfile]:
    """Return a profile by its interaction type key.

    Args:
        profile_name: One of the profile keys (e.g., "code_explanation").

    Returns:
        The InteractionProfile, or None if not found.
    """
    return _PROFILES.get(profile_name)


def list_profiles() -> list[InteractionProfile]:
    """Return all available interaction profiles."""
    return list(_PROFILES.values())
