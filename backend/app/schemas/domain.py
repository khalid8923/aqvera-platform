"""Schemas for the universal adaptive learning domain catalog and coverage."""

from pydantic import BaseModel
from typing import Optional, List


class DomainCoverage(BaseModel):
    key: str
    label: str
    description: Optional[str] = None
    is_active: bool
    verified_sources: int
    ingested_sources: int
    total_chunks: int
    total_concepts: int
    is_complete: bool


class DomainList(BaseModel):
    domains: List[DomainCoverage]
    total: int


class DomainDetail(BaseModel):
    key: str
    label: str
    description: Optional[str] = None
    is_active: bool
    verified_sources: int
    ingested_sources: int
    total_chunks: int
    total_concepts: int
    is_complete: bool


class ConceptRead(BaseModel):
    id: int
    key: str
    label: str
    description: Optional[str] = None
    difficulty_level: str
    order_index: int
    prerequisites: List[dict] = []

    class Config:
        from_attributes = True


class SubjectRead(BaseModel):
    id: int
    key: str
    label: str
    description: Optional[str] = None
    order_index: int
    concepts: List[ConceptRead] = []

    class Config:
        from_attributes = True


# --- Track / Specialization schemas ---


class TrackBase(BaseModel):
    key: str
    label: str
    description: Optional[str] = None
    order_index: Optional[int] = 0
    is_active: Optional[bool] = True
    status: Optional[str] = "published"
    difficulty_level: Optional[str] = None
    estimated_hours: Optional[float] = None


class TrackCreate(TrackBase):
    domain_id: int


class TrackUpdate(BaseModel):
    key: Optional[str] = None
    label: Optional[str] = None
    description: Optional[str] = None
    order_index: Optional[int] = None
    is_active: Optional[bool] = None
    status: Optional[str] = None
    difficulty_level: Optional[str] = None
    estimated_hours: Optional[float] = None


class TrackRead(TrackBase):
    id: int
    domain_id: int
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class TrackWithCourses(TrackRead):
    course_count: int = 0
    published_course_count: int = 0


class DomainWithTracks(BaseModel):
    key: str
    label: str
    description: Optional[str] = None
    is_active: bool
    order_index: int
    tracks: List[TrackRead] = []
    verified_sources: int = 0
    ingested_sources: int = 0
    total_chunks: int = 0
    total_concepts: int = 0
    is_complete: bool = False

    class Config:
        from_attributes = True
