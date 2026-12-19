"""Schemas for personalized learning paths."""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class PathStepResponse(BaseModel):
    step_id: int
    concept_key: Optional[str] = None
    concept_label: Optional[str] = None
    subject_label: Optional[str] = None
    step_type: str
    order_index: int
    rationale: Optional[str] = None
    mastery_threshold: float
    status: str


class LearningPathResponse(BaseModel):
    path_id: int
    domain_key: str
    domain_label: str
    starting_level: str
    status: str
    title: str
    description: Optional[str] = None
    steps: List[PathStepResponse]
    prerequisite_gaps: List[str]
    mastery_requirement: float


class LearningPathGenerateRequest(BaseModel):
    domain_key: str = Field(min_length=1, max_length=64)
    diagnostic_result_id: Optional[int] = None


class StepOutcomeRequest(BaseModel):
    path_id: int
    step_id: int
    mastered: bool
    score: Optional[float] = Field(default=None, ge=0, le=1)


class StepOutcomeResponse(BaseModel):
    path_id: int
    step_id: int
    step_status: str
    mastered: bool
    revision: Optional[Dict[str, Any]] = None


class ConceptMasteryResponse(BaseModel):
    concept_key: str
    concept_label: str
    difficulty_level: str
    estimated_mastery: float
    confidence: float
    evidence_count: int
    mastery_state: str
