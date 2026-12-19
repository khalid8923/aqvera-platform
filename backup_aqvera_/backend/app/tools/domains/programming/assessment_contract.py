"""Assessment engine contracts (import-compatibility stubs).

Defines the data structures, constants, and helper functions imported by
``ai/agents/programming/assessment_engine.py`` so the Programming AI agent
package imports cleanly.

These are minimal data-contract stubs. The question bank, evaluation, and
source-verification logic lives in
``ai/agents/programming/assessment_engine.py`` (TASK 08), which is out of
scope for Phase 2.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Verification / ingestion statuses
# ---------------------------------------------------------------------------

VERIFIED = "verified"
NEEDS_VERIFICATION = "needs_verification"
REJECTED = "rejected"
INGESTED = "ingested"
PARTIAL = "partial"
NOT_INGESTED = "not_ingested"

VERIFIED_SOURCES: List[str] = []
NEEDS_VERIFICATION_SOURCES: List[str] = []
REJECTED_SOURCES: List[str] = []
INGESTED_SOURCES: List[str] = []
PARTIAL_SOURCES: List[str] = []
NOT_INGESTED_SOURCES: List[str] = []


# ---------------------------------------------------------------------------
# Source / bibliographic records
# ---------------------------------------------------------------------------


@dataclass
class ProgrammingSourceReference:
    source_id: str
    title: str
    url: Optional[str] = None


@dataclass
class ProgrammingBibliographicRecord:
    record_id: str
    title: str
    authors: List[str] = field(default_factory=list)
    year: Optional[int] = None


@dataclass
class ProgrammingSourcePage:
    page_number: int
    content: str = ""
    source_id: Optional[str] = None


@dataclass
class ProgrammingSourceChunk:
    chunk_id: str
    content: str = ""
    page: Optional[int] = None
    source_id: Optional[str] = None


@dataclass
class ProgrammingSourceEvidence:
    evidence_id: str
    chunk_id: str
    quote: str
    relevance_score: float = 0.0


@dataclass
class ProgrammingEdition:
    edition_id: str
    title: str
    version: Optional[str] = None


@dataclass
class ProgrammingVerificationStatus:
    source_id: str
    status: str = NEEDS_VERIFICATION
    verified_at: Optional[str] = None
    notes: Optional[str] = None


@dataclass
class ProgrammingIngestionStatus:
    source_id: str
    status: str = NOT_INGESTED
    ingested_at: Optional[str] = None
    chunks: int = 0


@dataclass
class ProgrammingCourseSourceLink:
    course_id: str
    source_id: str


@dataclass
class ProgrammingQuestionReference:
    question_id: str
    source_id: Optional[str] = None


@dataclass
class ProgrammingAssessmentReference:
    assessment_id: str
    source_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Question / assessment / result contracts
# ---------------------------------------------------------------------------


@dataclass
class ProgrammingQuestion:
    id: str
    title: str
    prompt: str
    language: str = "python"
    difficulty: str = "beginner"
    difficulty_level: str = "beginner"
    question_type: str = "short_answer"
    tags: List[str] = field(default_factory=list)
    domain_key: Optional[str] = None
    track_key: Optional[str] = None
    course_id: Optional[int] = None
    lesson_id: Optional[int] = None
    topic_id: Optional[int] = None
    learning_objective: Optional[str] = None
    is_published: bool = True
    max_score: float = 1.0
    reference: Optional[ProgrammingQuestionReference] = None


@dataclass
class ProgrammingAssessment:
    id: str
    blueprint_id: Optional[str] = None
    title: str = ""
    questions: List[ProgrammingQuestion] = field(default_factory=list)
    reference: Optional[ProgrammingAssessmentReference] = None

    def __post_init__(self):
        if self.blueprint_id is None:
            self.blueprint_id = self.id
        if not self.title:
            self.title = self.id


@dataclass
class ProgrammingQuestionBank:
    id: str
    name: str
    questions: List[ProgrammingQuestion] = field(default_factory=list)


@dataclass
class ProgrammingAssessmentResult:
    assessment_id: str
    total: int = 0
    correct: int = 0
    score: float = 0.0


@dataclass
class ProgrammingEvaluationResult:
    question_id: str
    question_type: str = "short_answer"
    result: str = "pending"
    score: Optional[float] = None
    confidence: str = "low"
    feedback: str = ""
    corrected_code: Optional[str] = None
    evaluation_method: str = "none"
    sources: List[str] = field(default_factory=list)
    code_executed: bool = False
    confirmed_findings: List[str] = field(default_factory=list)
    potential_issues: List[str] = field(default_factory=list)
    suggested_fix: Optional[str] = None
    execution_required: bool = False
    learning_point: Optional[str] = None
    next_step: Optional[str] = None
    assumptions: List[str] = field(default_factory=list)
    evidence_type: str = "uncertain"


# ---------------------------------------------------------------------------
# Helper functions (stubs)
# ---------------------------------------------------------------------------


def mark_verified(source_id: str) -> str:
    """Mark a source as verified (stub)."""
    return VERIFIED


def mark_source_verified(source_id: str) -> str:
    """Mark a source as verified (stub)."""
    return VERIFIED


def mark_source_needs_verification(source_id: str) -> str:
    """Mark a source as needs verification (stub)."""
    return NEEDS_VERIFICATION


def mark_source_rejected(source_id: str) -> str:
    """Mark a source as rejected (stub)."""
    return REJECTED


def mark_source_ingested(source_id: str) -> str:
    """Mark a source as ingested (stub)."""
    return INGESTED


def mark_source_partial(source_id: str) -> str:
    """Mark a source as partial (stub)."""
    return PARTIAL


def mark_source_not_ingested(source_id: str) -> str:
    """Mark a source as not ingested (stub)."""
    return NOT_INGESTED


def registry_summary() -> dict:
    """Return a summary of the source registry (stub)."""
    return {
        "verified": len(VERIFIED_SOURCES),
        "needs_verification": len(NEEDS_VERIFICATION_SOURCES),
        "rejected": len(REJECTED_SOURCES),
        "ingested": len(INGESTED_SOURCES),
        "partial": len(PARTIAL_SOURCES),
    }


def domain_coverage(domain_key: str) -> dict:
    """Return domain coverage stats (stub)."""
    return {"domain_key": domain_key, "coverage": 0.0}


def source_registry_summary() -> dict:
    """Return source registry summary (stub)."""
    return registry_summary()


__all__: List[str] = [
    "VERIFIED",
    "NEEDS_VERIFICATION",
    "REJECTED",
    "INGESTED",
    "PARTIAL",
    "NOT_INGESTED",
    "VERIFIED_SOURCES",
    "NEEDS_VERIFICATION_SOURCES",
    "REJECTED_SOURCES",
    "INGESTED_SOURCES",
    "PARTIAL_SOURCES",
    "NOT_INGESTED_SOURCES",
    "ProgrammingQuestion",
    "ProgrammingAssessment",
    "ProgrammingQuestionBank",
    "ProgrammingAssessmentResult",
    "ProgrammingEvaluationResult",
    "ProgrammingQuestionReference",
    "ProgrammingAssessmentReference",
    "ProgrammingSourceReference",
    "ProgrammingBibliographicRecord",
    "ProgrammingEdition",
    "ProgrammingSourcePage",
    "ProgrammingSourceChunk",
    "ProgrammingSourceEvidence",
    "ProgrammingVerificationStatus",
    "ProgrammingIngestionStatus",
    "ProgrammingCourseSourceLink",
    "mark_verified",
    "registry_summary",
    "domain_coverage",
    "source_registry_summary",
    "mark_source_verified",
    "mark_source_needs_verification",
    "mark_source_rejected",
    "mark_source_ingested",
    "mark_source_partial",
    "mark_source_not_ingested",
]
