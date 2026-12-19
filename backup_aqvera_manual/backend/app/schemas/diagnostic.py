"""Schemas for the student diagnostic engine."""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class DiagnosticStartRequest(BaseModel):
    domain_key: str = Field(min_length=1, max_length=64)
    educational_background: Optional[str] = Field(default=None, max_length=2000)
    self_assessment: Optional[str] = Field(default=None, max_length=2000)


class DiagnosticQuestionResponse(BaseModel):
    question_id: int
    concept_key: Optional[str] = None
    concept_label: Optional[str] = None
    question_text: str
    question_type: str
    options: Optional[List[str]] = None
    difficulty: str
    order_index: int


class DiagnosticNextResponse(BaseModel):
    session_id: int
    status: str
    question: Optional[DiagnosticQuestionResponse] = None
    completed: bool
    result: Optional[Dict[str, Any]] = None
    message: str


class DiagnosticAnswerSubmit(BaseModel):
    session_id: int
    answer_text: Optional[str] = None
    selected_option: Optional[str] = None


class DiagnosticResultResponse(BaseModel):
    session_id: int
    level: str
    confidence: float
    strengths: List[str]
    weaknesses: List[str]
    misconceptions: List[str]
    missing_prerequisites: List[str]
    concept_levels: Dict[str, str]
    assessed_count: int
