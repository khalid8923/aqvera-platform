"""Personalized assistance engine for the Programming domain.

Uses student proficiency and progress evidence to adjust difficulty,
detect conceptual gaps, suggest prerequisites, change explanation depth,
recommend exercises, and provide progressive hints.

The AI must not invent mastery levels or student performance data.
It uses only what the adaptive engine provides.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class PersonalizationResult:
    adjusted_difficulty: str
    explanation_depth: str  # "shallow" | "moderate" | "deep"
    detected_gaps: list[str]
    prerequisite_suggestions: list[str]
    progressive_hint: Optional[str]
    exercise_recommendation: Optional[str]
    reasoning: str


def personalize_for_student(
    *,
    student_level: str,
    topic: Optional[str] = None,
    mastery_evidence: Optional[dict[str, float]] = None,
    learning_objective: Optional[str] = None,
    question: Optional[str] = None,
    feature_id: Optional[str] = None,
) -> PersonalizationResult:
    """Personalize Programming assistance for a student.

    Uses only evidence provided by the adaptive engine or explicit
    request context. Does not invent mastery levels or performance data.

    Args:
        student_level: Current student level from adaptive engine
            ("beginner" | "intermediate" | "advanced").
        topic: Current topic being studied, if any.
        mastery_evidence: Dict of topic -> mastery score (0.0 to 1.0)
            from the adaptive engine. Topics below 0.5 indicate gaps.
        learning_objective: Current learning objective, if any.
        question: Student's question, if any.
        feature_id: Feature ID that invoked personalization, if any.

    Returns:
        PersonalizationResult with adjusted difficulty, depth, gaps,
        prerequisites, hints, and exercise recommendations.
    """
    mastery_evidence = mastery_evidence or {}

    # Detect conceptual gaps from mastery evidence
    detected_gaps = [
        topic_name
        for topic_name, score in mastery_evidence.items()
        if score < 0.5
    ]

    # Adjust explanation depth based on level
    depth_map = {
        "beginner": "shallow",
        "intermediate": "moderate",
        "advanced": "deep",
    }
    explanation_depth = depth_map.get(student_level, "moderate")

    # Adjust difficulty based on level and gaps
    if detected_gaps and student_level != "beginner":
        adjusted_difficulty = "beginner"
        reasoning = (
            f"Detected gaps in {', '.join(detected_gaps)}. "
            f"Adjusting difficulty from {student_level} to beginner "
            "to address foundational gaps."
        )
    else:
        adjusted_difficulty = student_level
        reasoning = (
            f"Maintaining {student_level} difficulty. "
            + (
                f"Detected gaps in {', '.join(detected_gaps)}."
                if detected_gaps
                else "No significant gaps detected."
            )
        )

    # Suggest prerequisites based on gaps
    prerequisite_suggestions = [
        f"Review {gap} fundamentals before advancing." for gap in detected_gaps
    ]

    # Progressive hint (socratic approach - don't reveal complete answers)
    progressive_hint: Optional[str] = None
    if question:
        progressive_hint = (
            f"Consider what you know about {topic or 'this topic'}. "
            "What is the first step you would take?"
        )

    # Exercise recommendation matched to level
    exercise_recommendation: Optional[str] = None
    if student_level == "beginner":
        exercise_recommendation = "Practice writing simple functions with clear inputs and outputs."
    elif student_level == "intermediate":
        exercise_recommendation = "Implement a small module with error handling and unit tests."
    else:
        exercise_recommendation = "Design a solution that handles edge cases and optimize for performance."

    if learning_objective:
        exercise_recommendation += (
            f" Focus on achieving: {learning_objective}."
        )

    return PersonalizationResult(
        adjusted_difficulty=adjusted_difficulty,
        explanation_depth=explanation_depth,
        detected_gaps=detected_gaps,
        prerequisite_suggestions=prerequisite_suggestions,
        progressive_hint=progressive_hint,
        exercise_recommendation=exercise_recommendation,
        reasoning=reasoning,
    )
