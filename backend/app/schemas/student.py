"""Student intelligence schemas: teaching preferences, profile, memory,
misconceptions, and study recommendations."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# --- Teaching preferences ---

EXPLANATION_DEPTH_CHOICES = ["simple", "standard", "detailed", "very_detailed"]
TEACHING_STYLE_CHOICES = ["step_by_step", "concept_first", "practical_examples", "visual_explanation", "question_based", "socratic_dialogue"]
RESPONSE_FORMAT_CHOICES = ["short_explanations", "structured_explanations", "tables_where_useful", "worked_examples", "practice_after_explanations"]
LANGUAGE_CHOICES = ["en", "ar", "mixed"]
LEARNING_PACE_CHOICES = ["slow_and_detailed", "normal", "fast_revision"]
DIFFICULTY_CHOICES = ["beginner", "intermediate", "advanced", "adaptive"]
TEACHING_INTERACTION_CHOICES = ["explain_first", "ask_questions_first", "explain_then_practice", "test_knowledge_before_explanation"]


class TeachingPreferenceBase(BaseModel):
    explanation_depth: Optional[str] = Field(default="standard")
    teaching_style: Optional[str] = Field(default="step_by_step")
    response_format: Optional[str] = Field(default="structured_explanations")
    language: Optional[str] = Field(default="en")
    learning_pace: Optional[str] = Field(default="normal")
    difficulty: Optional[str] = Field(default="adaptive")
    teaching_interaction: Optional[str] = Field(default="explain_then_practice")
    per_conversation_overrides: Optional[dict] = None


class TeachingPreferenceUpdate(TeachingPreferenceBase):
    pass


class TeachingPreferenceRead(TeachingPreferenceBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Student profile ---

class StudentProfileBase(BaseModel):
    learning_goals: Optional[str] = None
    academic_interests: Optional[List[str]] = None
    study_level: Optional[str] = None
    preferred_teaching_language: Optional[str] = None
    language_proficiency: Optional[str] = None
    long_term_objectives: Optional[str] = None
    active_courses: Optional[List[int]] = None


class StudentProfileUpdate(StudentProfileBase):
    pass


class StudentProfileRead(StudentProfileBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Memory records ---

class MemoryRecordBase(BaseModel):
    scope: str
    course_id: Optional[int] = None
    topic_id: Optional[int] = None
    content: str
    source: Optional[str] = None
    confidence: Optional[float] = 1.0
    is_explicit: Optional[bool] = False


class MemoryRecordCreate(MemoryRecordBase):
    pass


class MemoryRecordRead(MemoryRecordBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Misconceptions ---

class MisconceptionBase(BaseModel):
    topic_id: Optional[int] = None
    course_id: Optional[int] = None
    description: str
    evidence: Optional[str] = None
    confidence: Optional[float] = 0.0
    suggested_remediation: Optional[str] = None
    status: Optional[str] = "open"


class MisconceptionCreate(MisconceptionBase):
    pass


class MisconceptionRead(MisconceptionBase):
    id: int
    user_id: int
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Study recommendations ---

class StudyRecommendationBase(BaseModel):
    course_id: Optional[int] = None
    topic_id: Optional[int] = None
    type: str
    reason: str
    evidence: Optional[str] = None
    priority: Optional[str] = "medium"
    suggested_action: Optional[str] = None
    status: Optional[str] = "active"


class StudyRecommendationCreate(StudyRecommendationBase):
    pass


class StudyRecommendationRead(StudyRecommendationBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
