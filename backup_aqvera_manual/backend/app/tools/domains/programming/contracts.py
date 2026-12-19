"""Programming domain contracts: Pydantic models and resolution dataclasses.

Defines the ``ProgrammingAIContext`` Pydantic contract (mirrored in the
frontend at
frontend/src/app/learn/[domain]/workspace/programming/__types__/programming.ts)
and the context-resolution dataclasses used by the Programming AI agent layer.

All fields are optional except ``question``; missing information is reported
honestly rather than fabricated. This module imports only the standard library
and pydantic, so it can be unit-tested in isolation without pulling in the full
``app.tools.domains`` package (currently blocked by a pre-existing broken import
in ``domains/biology.py``, unrelated to Programming).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from pydantic import BaseModel


class ProgrammingAIContext(BaseModel):
    """Context for a Programming AI request.

    Mirrors frontend/src/app/learn/[domain]/workspace/programming/__types__/programming.ts
    ``ProgrammingAIContext`` so backend and frontend stay in sync.
    """

    domain_key: str = "programming"
    track_key: Optional[str] = None
    course_id: Optional[int] = None
    lesson_id: Optional[int] = None
    topic: Optional[str] = None
    learning_objective: Optional[str] = None
    student_level: str = "beginner"
    question: str = ""
    code_snippet: Optional[str] = None
    execution_output: Optional[str] = None
    feature_id: str = ""
    mode: str = "explain"
    language: str = "en"

    model_config = {"extra": "forbid"}


@dataclass
class ContextProvenance:
    """Provenance metadata for a resolved ``ProgrammingAIContext``."""

    domain_resolved: bool = False
    track_resolved: bool = False
    course_resolved: bool = False
    lesson_resolved: bool = False
    topic_resolved: bool = False
    student_level_resolved: bool = False
    code_provided: bool = False
    execution_output_provided: bool = False
    missing_fields: List[str] = field(default_factory=list)

    @property
    def completeness_score(self) -> float:
        """Fraction of core context fields that were resolved (0.0 to 1.0)."""
        resolved = sum(
            [
                int(self.domain_resolved),
                int(self.track_resolved),
                int(self.course_resolved),
                int(self.lesson_resolved),
                int(self.topic_resolved),
                int(self.student_level_resolved),
            ]
        )
        return resolved / 6.0


@dataclass
class ContextResolutionResult:
    """Result of resolving a ``ProgrammingAIContext`` from trusted backend sources."""

    context: ProgrammingAIContext
    provenance: ContextProvenance
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0
