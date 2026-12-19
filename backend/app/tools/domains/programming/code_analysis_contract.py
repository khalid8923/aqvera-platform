"""Code analysis contracts for the Programming code understanding engine.

Defines the analysis intents, error categories, location/findings dataclasses,
and the ``CodeAnalysisRequest`` / ``CodeAnalysisResponse`` Pydantic contracts
used by ``ai/agents/programming/code_understanding_engine.py`` (TASK 06).

This module imports only the standard library and pydantic, so it can be
unit-tested in isolation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional

from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Analysis intents
# ---------------------------------------------------------------------------

ANALYSIS_INTENT_EXPLAIN_CODE = "EXPLAIN_CODE"
ANALYSIS_INTENT_FIND_SYNTAX_ERROR = "FIND_SYNTAX_ERROR"
ANALYSIS_INTENT_FIND_RUNTIME_ERROR = "FIND_RUNTIME_ERROR"
ANALYSIS_INTENT_FIND_LOGIC_ERROR = "FIND_LOGIC_ERROR"
ANALYSIS_INTENT_DEBUG_CODE = "DEBUG_CODE"
ANALYSIS_INTENT_REVIEW_CODE = "REVIEW_CODE"
ANALYSIS_INTENT_ANALYZE_ALGORITHM = "ANALYZE_ALGORITHM"

VALID_ANALYSIS_INTENTS: set[str] = {
    ANALYSIS_INTENT_EXPLAIN_CODE,
    ANALYSIS_INTENT_FIND_SYNTAX_ERROR,
    ANALYSIS_INTENT_FIND_RUNTIME_ERROR,
    ANALYSIS_INTENT_FIND_LOGIC_ERROR,
    ANALYSIS_INTENT_DEBUG_CODE,
    ANALYSIS_INTENT_REVIEW_CODE,
    ANALYSIS_INTENT_ANALYZE_ALGORITHM,
}


# ---------------------------------------------------------------------------
# Error categories
# ---------------------------------------------------------------------------

ERROR_CATEGORY_SYNTAX = "syntax"
ERROR_CATEGORY_RUNTIME = "runtime"
ERROR_CATEGORY_LOGIC = "logic"
ERROR_CATEGORY_ENVIRONMENT = "environment"
ERROR_CATEGORY_UNCLASSIFIED = "unclassified"


# ---------------------------------------------------------------------------
# Location and findings dataclasses
# ---------------------------------------------------------------------------


@dataclass
class CodeLocation:
    """Location of a code element within a source file."""

    line: Optional[int] = None
    column: Optional[int] = None
    length: Optional[int] = None


@dataclass
class ConfirmedFinding:
    """A confirmed issue found in the code."""

    category: str
    message: str
    location: Optional[CodeLocation] = None
    severity: Optional[str] = None


@dataclass
class PotentialIssue:
    """A potential issue (hypothesis) in the code, not a confirmed defect."""

    category: str
    message: str
    location: Optional[CodeLocation] = None
    severity: Optional[str] = None
    confidence: Optional[str] = None


# ---------------------------------------------------------------------------
# Pydantic contracts
# ---------------------------------------------------------------------------


class CodeAnalysisRequest(BaseModel):
    """Request for code understanding / debugging analysis."""

    code: str
    language: str = "python"
    language_version: Optional[str] = None
    framework: Optional[str] = None
    file_name: Optional[str] = None
    imports: Optional[List[str]] = None
    error_message: Optional[str] = None
    execution_output: Optional[str] = None
    analysis_intent: str = ANALYSIS_INTENT_EXPLAIN_CODE
    student_level: Optional[str] = None
    feature_id: str = ""

    model_config = {"extra": "forbid"}


class CodeAnalysisResponse(BaseModel):
    """Structured response from code understanding / debugging analysis."""

    analysis_summary: str
    detected_language: str
    error_category: Optional[str] = None
    severity: Optional[str] = None
    confidence: Optional[str] = None
    confirmed_findings: List[ConfirmedFinding] = field(default_factory=list)
    potential_issues: List[PotentialIssue] = field(default_factory=list)
    explanation: Optional[str] = None
    suggested_correction: Optional[str] = None
    corrected_code: Optional[str] = None
    assumptions: List[str] = field(default_factory=list)
    execution_limitation: Optional[str] = None
    learning_takeaway: Optional[str] = None
    follow_up_required: Optional[str] = None
    analysis_intent: str = ANALYSIS_INTENT_EXPLAIN_CODE
    student_level: str = "beginner"
    feature_id: str = ""
    evidence_type: str = "uncertain"
    code_executed: bool = False
    provenance_note: Optional[str] = None

    model_config = {"extra": "forbid"}


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class CodeAnalysisError(Exception):
    """Error raised during code understanding / debugging analysis."""

    def __init__(self, code: str, message: str, recoverable: bool = True) -> None:
        self.code = code
        self.message = message
        self.recoverable = recoverable
        super().__init__(message)


__all__: List[str] = [
    "ANALYSIS_INTENT_ANALYZE_ALGORITHM",
    "ANALYSIS_INTENT_DEBUG_CODE",
    "ANALYSIS_INTENT_EXPLAIN_CODE",
    "ANALYSIS_INTENT_FIND_LOGIC_ERROR",
    "ANALYSIS_INTENT_FIND_RUNTIME_ERROR",
    "ANALYSIS_INTENT_FIND_SYNTAX_ERROR",
    "ANALYSIS_INTENT_REVIEW_CODE",
    "CodeAnalysisError",
    "CodeAnalysisRequest",
    "CodeAnalysisResponse",
    "CodeLocation",
    "ConfirmedFinding",
    "ERROR_CATEGORY_ENVIRONMENT",
    "ERROR_CATEGORY_LOGIC",
    "ERROR_CATEGORY_RUNTIME",
    "ERROR_CATEGORY_SYNTAX",
    "ERROR_CATEGORY_UNCLASSIFIED",
    "PotentialIssue",
    "VALID_ANALYSIS_INTENTS",
]
