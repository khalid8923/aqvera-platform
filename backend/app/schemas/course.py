from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from app.schemas.study import TopicRead


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserRead(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class CourseBase(BaseModel):
    title: str
    university: Optional[str] = None
    department: Optional[str] = None
    course_code: Optional[str] = None
    semester: Optional[str] = None
    description: Optional[str] = None
    primary_language: Optional[str] = "en"
    subject_domain: Optional[str] = None
    track_id: Optional[int] = None
    domain_key: Optional[str] = None
    difficulty_level: Optional[str] = None
    estimated_hours: Optional[float] = None
    prerequisites: Optional[str] = None
    learning_outcomes: Optional[str] = None
    teaching_format: Optional[str] = None
    resources: Optional[str] = None
    is_published: Optional[bool] = False


class CourseCreate(CourseBase):
    is_archived: Optional[bool] = None


class CourseUpdate(BaseModel):
    title: Optional[str] = None
    university: Optional[str] = None
    department: Optional[str] = None
    course_code: Optional[str] = None
    semester: Optional[str] = None
    description: Optional[str] = None
    primary_language: Optional[str] = None
    subject_domain: Optional[str] = None
    track_id: Optional[int] = None
    domain_key: Optional[str] = None
    difficulty_level: Optional[str] = None
    estimated_hours: Optional[float] = None
    prerequisites: Optional[str] = None
    learning_outcomes: Optional[str] = None
    teaching_format: Optional[str] = None
    resources: Optional[str] = None
    is_archived: Optional[bool] = None
    is_published: Optional[bool] = None


class CourseRead(CourseBase):
    id: int
    owner_id: int
    is_archived: bool
    is_published: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Lessons ---

class LessonBase(BaseModel):
    title: str
    content: Optional[str] = None
    content_type: Optional[str] = "text"
    order_index: Optional[int] = 0
    estimated_minutes: Optional[int] = None
    is_published: Optional[bool] = True


class LessonCreate(LessonBase):
    topic_id: int


class LessonUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    content_type: Optional[str] = None
    order_index: Optional[int] = None
    estimated_minutes: Optional[int] = None
    is_published: Optional[bool] = None


class LessonRead(LessonBase):
    id: int
    topic_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Enrollments ---

class EnrollmentBase(BaseModel):
    course_id: int


class EnrollmentCreate(EnrollmentBase):
    pass


class EnrollmentRead(EnrollmentBase):
    id: int
    user_id: int
    status: str
    enrolled_at: datetime
    completed_at: Optional[datetime] = None
    last_lesson_id: Optional[int] = None
    last_accessed_at: Optional[datetime] = None
    course: Optional[CourseRead] = None

    class Config:
        from_attributes = True


# --- Lesson progress ---

class LessonProgressBase(BaseModel):
    lesson_id: int
    status: Optional[str] = None  # not_started | in_progress | completed


class LessonProgressCreate(LessonProgressBase):
    pass


class LessonProgressRead(LessonProgressBase):
    id: int
    enrollment_id: int
    user_id: int
    completed_at: Optional[datetime] = None
    time_spent_seconds: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Course progress rollup ---

class LessonProgressSummary(BaseModel):
    lesson_id: int
    title: str
    order_index: int
    status: str
    completed_at: Optional[datetime] = None
    estimated_minutes: Optional[int] = None


class CourseProgressRead(BaseModel):
    course_id: int
    title: str
    status: str  # active | completed | not_enrolled
    enrollment_id: Optional[int] = None
    total_lessons: int
    completed_lessons: int
    remaining_lessons: int
    percent_complete: float
    last_lesson_id: Optional[int] = None
    last_accessed_at: Optional[datetime] = None
    lessons: List[LessonProgressSummary] = []

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class ErrorResponse(BaseModel):
    detail: str


# --- Modules ---

class ModuleBase(BaseModel):
    title: str
    description: Optional[str] = None
    order_index: Optional[int] = 0
    estimated_hours: Optional[float] = None


class ModuleCreate(ModuleBase):
    pass


class ModuleUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    order_index: Optional[int] = None
    estimated_hours: Optional[float] = None


class ModuleRead(ModuleBase):
    id: int
    course_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ModuleWithTopics(ModuleRead):
    topics: List[TopicRead] = []

    class Config:
        from_attributes = True
