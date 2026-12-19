"""Explanation response contract for the Programming educational explanation engine.

Defines structured Pydantic models for AI-generated explanations so that
responses are consistent, validateable, and compatible with existing feature
contracts. No new public API format is introduced; these models describe
internal data flow within the Programming module.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class CodeExample(BaseModel):
    """A code example included in an explanation.

    Examples are illustrative unless explicitly marked executable. The
    engine must not claim an example was executed unless it was actually
    run in an authorized sandbox.
    """

    language: str = Field(
        default="python",
        pattern=r"^[a-zA-Z0-9_+-]+$",
        description="Programming language of the example.",
    )
    code: str = Field(
        ...,
        min_length=1,
        description="Example source code.",
    )
    description: str = Field(
        default="",
        description="Human-readable description of what the example demonstrates.",
    )
    is_executable: bool = Field(
        default=False,
        description="True only if the example was actually executed in a sandbox.",
    )
    assumptions: list[str] = Field(
        default_factory=list,
        description="Assumptions about libraries, frameworks, or runtime versions.",
    )


class ExplanationResponse(BaseModel):
    """Structured response from the Programming explanation engine.

    Not every field is required for every explanation. The main_explanation
    is always present; optional fields provide additional structure when
    the AI generates them.
    """

    main_explanation: str = Field(
        ...,
        min_length=1,
        description="The primary explanation text.",
    )
    explanation_steps: list[str] = Field(
        default_factory=list,
        description="Numbered steps for step-by-step explanations.",
    )
    terminology: list[str] = Field(
        default_factory=list,
        description="Key terms introduced, with brief definitions.",
    )
    code_examples: list[CodeExample] = Field(
        default_factory=list,
        description="Code examples illustrating the concept.",
    )
    misconceptions: list[str] = Field(
        default_factory=list,
        description="Common misconceptions addressed by the explanation.",
    )
    summary: str | None = Field(
        default=None,
        description="Concise summary of key points.",
    )
    follow_up_question: str | None = Field(
        default=None,
        description="Optional follow-up to check understanding.",
    )
    evidence_type: str = Field(
        default="external",
        pattern=r"^(source|external|inference|uncertain)$",
        description="Evidence classification: source (verified), external (model knowledge), inference (reasoned), uncertain (insufficient evidence).",
    )
    mode: str = Field(
        ...,
        pattern=r"^(explain|step_by_step|simplify|examples|socratic|review|problem|misconception|summary|practice)$",
        description="Explanation mode used.",
    )
    student_level: str = Field(
        ...,
        pattern=r"^(beginner|intermediate|advanced)$",
        description="Difficulty level the explanation was targeted at.",
    )
    feature_id: str = Field(
        ...,
        pattern=r"^PRG-\d{2}$",
        description="Feature ID that invoked the explanation.",
    )
    provenance_note: str | None = Field(
        default=None,
        description="Note about context completeness or missing fields.",
    )

    @field_validator("main_explanation")
    @classmethod
    def _non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("main_explanation must not be empty")
        return v.strip()


class ExplanationError(BaseModel):
    """Error information when explanation generation fails."""

    code: str = Field(..., description="Error code.")
    message: str = Field(..., description="Human-readable error message.")
    recoverable: bool = Field(
        default=True,
        description="Whether the request can be retried with modified input.",
    )
