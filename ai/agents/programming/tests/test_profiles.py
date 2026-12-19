"""Tests for Programming AI interaction profiles."""

from ai.agents.programming.profiles import (
    PROGRAMMING_INTERACTION_PROFILES,
    CONCEPT_EXPLANATION,
    CODE_EXPLANATION,
    DEBUGGING_ASSISTANCE,
    CODE_REVIEW,
    ALGORITHM_EXPLANATION,
    EXERCISE_ASSISTANCE,
    GUIDED_LEARNING,
    TECHNICAL_QA,
    get_profile_for_feature,
    get_profile_by_name,
    list_profiles,
)


def test_all_profiles_have_required_fields():
    """Every profile must have name, feature_ids, and recommended_mode."""
    for profile in PROGRAMMING_INTERACTION_PROFILES.values():
        assert profile.name
        assert isinstance(profile.feature_ids, list)
        assert profile.recommended_mode


def test_concept_explanation_profile():
    """Concept explanation should require question and student_level."""
    assert CONCEPT_EXPLANATION.name == "Concept Explanation"
    assert "PRG-01" in CONCEPT_EXPLANATION.feature_ids
    assert "question" in CONCEPT_EXPLANATION.required_context
    assert "student_level" in CONCEPT_EXPLANATION.required_context
    assert "code_snippet" not in CONCEPT_EXPLANATION.not_applicable


def test_code_explanation_profile():
    """Code explanation should require code_snippet."""
    assert CODE_EXPLANATION.name == "Code Explanation"
    assert "code_snippet" in CODE_EXPLANATION.required_context
    assert CODE_EXPLANATION.max_code_chars == 6000


def test_debugging_assistance_profile():
    """Debugging should allow execution_output."""
    assert DEBUGGING_ASSISTANCE.name == "Debugging Assistance"
    assert "execution_output" in DEBUGGING_ASSISTANCE.optional_context
    assert DEBUGGING_ASSISTANCE.max_output_chars == 4000


def test_code_review_profile():
    """Code review should require code_snippet."""
    assert CODE_REVIEW.name == "Code Review"
    assert "PRG-06" in CODE_REVIEW.feature_ids
    assert "PRG-40" in CODE_REVIEW.feature_ids
    assert "execution_output" in CODE_REVIEW.not_applicable


def test_algorithm_explanation_profile():
    """Algorithm explanation should use step_by_step mode."""
    assert ALGORITHM_EXPLANATION.name == "Algorithm Explanation"
    assert ALGORITHM_EXPLANATION.recommended_mode == "step_by_step"


def test_exercise_assistance_profile():
    """Exercise assistance should be socratic mode."""
    assert EXERCISE_ASSISTANCE.name == "Exercise Assistance"
    assert EXERCISE_ASSISTANCE.recommended_mode == "socratic"
    assert "code_snippet" in EXERCISE_ASSISTANCE.not_applicable


def test_guided_learning_profile():
    """Guided learning should be socratic mode."""
    assert GUIDED_LEARNING.name == "Guided Learning"
    assert GUIDED_LEARNING.recommended_mode == "socratic"


def test_technical_qa_profile():
    """Technical Q&A should be explain mode with minimal context."""
    assert TECHNICAL_QA.name == "Technical Q&A"
    assert TECHNICAL_QA.recommended_mode == "explain"


def test_get_profile_for_feature_prg_01():
    """PRG-01 should map to Concept Explanation."""
    profile = get_profile_for_feature("PRG-01")
    assert profile.name == "Concept Explanation"


def test_get_profile_for_feature_prg_06():
    """PRG-06 should map to Code Review."""
    profile = get_profile_for_feature("PRG-06")
    assert profile.name == "Code Review"


def test_get_profile_for_feature_prg_40():
    """PRG-40 should map to Code Review."""
    profile = get_profile_for_feature("PRG-40")
    assert profile.name == "Code Review"


def test_get_profile_for_feature_prg_41():
    """PRG-41 should map to Guided Learning."""
    profile = get_profile_for_feature("PRG-41")
    assert profile.name == "Guided Learning"


def test_get_profile_for_unknown_feature():
    """Unknown feature should return Technical Q&A profile."""
    profile = get_profile_for_feature("PRG-99")
    assert profile.name == "Technical Q&A"


def test_get_profile_by_name():
    """Profile lookup by name should work."""
    profile = get_profile_by_name("code_explanation")
    assert profile is not None
    assert profile.name == "Code Explanation"


def test_get_profile_by_unknown_name():
    """Unknown name should return None."""
    assert get_profile_by_name("nonexistent") is None


def test_list_profiles():
    """list_profiles should return all profiles."""
    profiles = list_profiles()
    assert len(profiles) == 8
    names = {p.name for p in profiles}
    assert "Concept Explanation" in names
    assert "Code Explanation" in names
    assert "Debugging Assistance" in names
    assert "Code Review" in names
    assert "Algorithm Explanation" in names
    assert "Exercise Assistance" in names
    assert "Guided Learning" in names
    assert "Technical Q&A" in names
