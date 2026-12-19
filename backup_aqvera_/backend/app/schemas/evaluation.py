"""Schemas for the AI quality-assurance evaluation framework."""

from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class CaseResultRead(BaseModel):
    case_id: str
    domain: str
    component: str
    status: str  # pass | fail | skipped
    reason: str
    score: Optional[float] = None
    details: Dict[str, Any] = Field(default_factory=dict)


class EvaluationReportRead(BaseModel):
    generated_at: datetime
    provider_configured: bool
    total_cases: int
    passed: int
    failed: int
    skipped: int
    pass_rate: float
    meets_threshold: bool
    threshold_pass_rate: float = 0.80
    results: List[CaseResultRead]


class GoldenCaseRead(BaseModel):
    case_id: str
    domain: str
    concept: str
    question: str
    expected_keywords: List[str]
    expected_citation: bool
    difficulty: str
    learning_objective: str
    reviewed: bool
