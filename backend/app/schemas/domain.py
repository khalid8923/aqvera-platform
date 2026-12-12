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
