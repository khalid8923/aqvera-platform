"""Student intelligence schemas: teaching preferences, profile, memory,
misconceptions, and study recommendations."""

from pydantic import BaseModel, Field, field_validator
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


# --- Onboarding constants ---

EDUCATION_LEVEL_CHOICES = ["school", "university", "postgraduate", "independent", "other"]
INSTITUTION_TYPE_CHOICES = ["university", "school", "college", "other"]
ACADEMIC_YEAR_CHOICES = ["foundation", "year_1", "year_2", "year_3", "year_4", "year_5", "masters_year_1", "masters_year_2", "phd_year_1", "phd_year_2", "phd_year_3", "phd_year_4", "other"]
DAILY_STUDY_TIME_CHOICES = ["under_30", "30_60", "1_2", "2_4", "over_4", "variable"]
STUDY_PLAN_PREFERENCE_CHOICES = ["daily", "weekly", "none"]

PREFERRED_LANGUAGE_CHOICES = ["en", "ar", "mixed", "auto"]

LEARNING_GOAL_CHOICES = [
    "understand_courses",
    "prepare_exams",
    "solve_exercises",
    "learn_new_skills",
    "study_new_field",
    "improve_performance",
    "explore_advanced",
]

LEARNING_DIFFICULTY_CHOICES = [
    "complex_concepts",
    "theory_to_practice",
    "remembering",
    "finding_resources",
    "knowledge_gaps",
    "organizing_time",
]

EXPLANATION_PREFERENCE_CHOICES = [
    "simple_explanation",
    "detailed_academic",
    "step_by_step",
    "real_world_examples",
    "worked_problems",
    "visual_explanations",
]

TEACHING_INTERACTION_CHOICES_ONBOARDING = [
    "explain_first_test_me",
    "ask_questions_during",
    "explain_check_after_topic",
    "adapt_automatically",
]

ACADEMIC_INTEREST_DOMAINS = [
    "programming",
    "mathematics",
    "statistics",
    "physics",
    "chemistry",
    "biology",
    "medicine",
    "engineering",
    "history",
    "geography",
    "arabic_language",
    "english_language",
    "other_languages",
    "literature",
    "philosophy",
    "psychology",
    "sociology",
    "political_science",
    "economics",
    "business",
    "accounting",
    "sports_science",
]


def _validate_choices(values: Optional[List[str]], allowed: List[str], field_name: str) -> Optional[List[str]]:
    if values is None:
        return None
    for v in values:
        if v not in allowed:
            raise ValueError(f"{field_name} contains invalid value: {v}")
    return values


def _validate_single_choice(value: Optional[str], allowed: List[str], field_name: str) -> Optional[str]:
    if value is None:
        return None
    if value not in allowed:
        raise ValueError(f"{field_name} has invalid value: {value}")
    return value


# --- Student profile ---

class StudentProfileBase(BaseModel):
    # --- Legacy fields ---
    learning_goals: Optional[str] = None
    study_level: Optional[str] = None
    language_proficiency: Optional[str] = None
    long_term_objectives: Optional[str] = None
    active_courses: Optional[List[int]] = None

    # --- Step 1: Education ---
    education_level: Optional[str] = None
    country: Optional[str] = None
    institution_type: Optional[str] = None
    institution_name: Optional[str] = None

    # --- Step 2: Academic Information ---
    faculty: Optional[str] = None
    department: Optional[str] = None
    academic_year: Optional[str] = None
    subjects: Optional[List[str]] = None

    # --- Step 3: Academic Interests ---
    academic_interests: Optional[List[str]] = None

    # --- Step 4: Learning Goals & Difficulties ---
    learning_goals_list: Optional[List[str]] = None
    learning_difficulties: Optional[List[str]] = None

    # --- Step 5: Learning Preferences ---
    preferred_teaching_language: Optional[str] = None
    explanation_preferences: Optional[List[str]] = None
    teaching_interaction_pref: Optional[str] = None

    # --- Step 6: Study Habits ---
    daily_study_time: Optional[str] = None
    study_plan_preference: Optional[str] = None

    @field_validator("education_level")
    @classmethod
    def _validate_education_level(cls, v):
        return _validate_single_choice(v, EDUCATION_LEVEL_CHOICES, "education_level")

    @field_validator("institution_type")
    @classmethod
    def _validate_institution_type(cls, v):
        return _validate_single_choice(v, INSTITUTION_TYPE_CHOICES, "institution_type")

    @field_validator("academic_year")
    @classmethod
    def _validate_academic_year(cls, v):
        return _validate_single_choice(v, ACADEMIC_YEAR_CHOICES, "academic_year")

    @field_validator("academic_interests")
    @classmethod
    def _validate_academic_interests(cls, v):
        return _validate_choices(v, ACADEMIC_INTEREST_DOMAINS, "academic_interests")

    @field_validator("subjects")
    @classmethod
    def _validate_subjects(cls, v):
        if v is None:
            return None
        if len(v) > 20:
            raise ValueError("subjects must contain at most 20 items")
        return v

    @field_validator("learning_goals_list")
    @classmethod
    def _validate_learning_goals(cls, v):
        return _validate_choices(v, LEARNING_GOAL_CHOICES, "learning_goals_list")

    @field_validator("learning_difficulties")
    @classmethod
    def _validate_learning_difficulties(cls, v):
        return _validate_choices(v, LEARNING_DIFFICULTY_CHOICES, "learning_difficulties")

    @field_validator("preferred_teaching_language")
    @classmethod
    def _validate_preferred_language(cls, v):
        return _validate_single_choice(v, PREFERRED_LANGUAGE_CHOICES, "preferred_teaching_language")

    @field_validator("explanation_preferences")
    @classmethod
    def _validate_explanation_preferences(cls, v):
        return _validate_choices(v, EXPLANATION_PREFERENCE_CHOICES, "explanation_preferences")

    @field_validator("teaching_interaction_pref")
    @classmethod
    def _validate_teaching_interaction(cls, v):
        return _validate_single_choice(v, TEACHING_INTERACTION_CHOICES_ONBOARDING, "teaching_interaction_pref")

    @field_validator("daily_study_time")
    @classmethod
    def _validate_daily_study_time(cls, v):
        return _validate_single_choice(v, DAILY_STUDY_TIME_CHOICES, "daily_study_time")

    @field_validator("study_plan_preference")
    @classmethod
    def _validate_study_plan_preference(cls, v):
        return _validate_single_choice(v, STUDY_PLAN_PREFERENCE_CHOICES, "study_plan_preference")


class StudentProfileUpdate(StudentProfileBase):
    pass


class StudentProfileRead(StudentProfileBase):
    id: int
    user_id: int
    onboarding_completed: bool
    onboarding_step: Optional[str] = None
    profile_updated_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Onboarding status ---

class OnboardingStatus(BaseModel):
    onboarding_completed: bool
    onboarding_step: Optional[str] = None
    profile: Optional[StudentProfileRead] = None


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


# --- Adaptive teaching loop ---

ADAPTIVE_PHASE_CHOICES = ["understand", "teach", "test", "diagnose", "adapt", "track"]
ADAPTIVE_ISSUE_TYPE_CHOICES = [
    "conceptual_misunderstanding",
    "incorrect_formula",
    "incorrect_procedure",
    "calculation_mistake",
    "missing_prerequisite",
    "partial_understanding",
    "correct_understanding",
]
QUESTION_TYPE_CHOICES = ["multiple_choice", "true_false", "short_answer", "numerical"]


class AdaptiveSessionBase(BaseModel):
    course_id: Optional[int] = None
    lesson_id: Optional[int] = None
    topic_id: Optional[int] = None
    current_phase: Optional[str] = "understand"
    max_adaptations: Optional[int] = 3
    mode: str = "standard"


class AdaptiveSessionCreate(AdaptiveSessionBase):
    pass


class AdaptiveSessionRead(AdaptiveSessionBase):
    id: int
    user_id: int
    current_question_id: Optional[int] = None
    diagnosis: Optional[str] = None
    diagnosis_explanation: Optional[str] = None
    adaptation_count: int
    completed: bool
    completed_at: Optional[datetime] = None
    session_data: Optional[dict] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ComprehensionQuestionBase(BaseModel):
    assessment_question_id: Optional[int] = None
    question_text: str
    question_type: str
    options: Optional[List[str]] = None
    correct_answer: Optional[str] = None
    rubric: Optional[dict] = None
    source_evidence_ids: Optional[List[int]] = None
    points: Optional[float] = 1.0
    order_index: Optional[int] = 0
    is_ai_generated: Optional[bool] = False


class ComprehensionQuestionCreate(ComprehensionQuestionBase):
    pass


class ComprehensionQuestionRead(ComprehensionQuestionBase):
    id: int
    session_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class DiagnosisResultBase(BaseModel):
    question_id: Optional[int] = None
    answer_text: Optional[str] = None
    is_correct: Optional[bool] = None
    is_partial: Optional[bool] = False
    issue_type: Optional[str] = None
    explanation: Optional[str] = None
    recommended_action: Optional[str] = None
    source_grounded: Optional[bool] = False
    attempt_id: Optional[int] = None


class DiagnosisResultCreate(DiagnosisResultBase):
    pass


class DiagnosisResultRead(DiagnosisResultBase):
    id: int
    session_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Adaptive teaching request/response schemas ---

class AdaptiveStartRequest(BaseModel):
    course_id: int
    lesson_id: Optional[int] = None
    topic_id: Optional[int] = None
    mode: str = "standard"

    @field_validator("mode")
    @classmethod
    def _validate_mode(cls, v):
        if v not in ("standard", "pro_max"):
            raise ValueError('mode must be "standard" or "pro_max"')
        return v


class AdaptiveStartResponse(BaseModel):
    session_id: int
    phase: str
    mode: str
    message: str


class AdaptiveQuestionResponse(BaseModel):
    session_id: int
    phase: str
    question: Optional[ComprehensionQuestionRead] = None
    explanation: Optional[str] = None
    sources: Optional[list[dict]] = None
    message: str


class AdaptiveAnswerSubmit(BaseModel):
    session_id: Optional[int] = None
    answer_text: Optional[str] = None
    selected_option: Optional[str] = None


class AdaptiveDiagnosisResponse(BaseModel):
    session_id: int
    phase: str
    is_correct: Optional[bool] = None
    is_partial: bool
    issue_type: Optional[str] = None
    explanation: Optional[str] = None
    recommended_action: Optional[str] = None
    adapted_explanation: Optional[str] = None
    sources: Optional[list[dict]] = None
    next_question: Optional[ComprehensionQuestionRead] = None
    can_retry: bool
    can_continue: bool
    can_exit: bool
    message: str


class AdaptiveSessionStatus(BaseModel):
    session_id: int
    phase: str
    adaptation_count: int
    max_adaptations: int
    completed: bool
    can_retry: bool
    can_continue: bool
    can_exit: bool

