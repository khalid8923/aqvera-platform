"""Schemas for admin content management, coverage dashboard, and media jobs."""

from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# ---------------------------------------------------------------------------
# Content coverage dashboard
# ---------------------------------------------------------------------------


class DomainCoverageRead(BaseModel):
    key: str
    label: str
    is_active: bool
    verified_sources: int
    ingested_sources: int
    total_chunks: int
    total_concepts: int
    published_lessons: int
    learning_objectives: int
    assessments: int
    is_complete: bool
    readiness: str  # ready | partial | not_ready


class ContentCoverageRead(BaseModel):
    domains: List[DomainCoverageRead]
    total_domains: int
    ready_domains: int
    generated_at: datetime


# ---------------------------------------------------------------------------
# Media jobs
# ---------------------------------------------------------------------------


class MediaJobBase(BaseModel):
    job_type: str = Field(min_length=1, max_length=32)
    domain_key: Optional[str] = Field(None, max_length=64)
    title: str = Field(min_length=1, max_length=255)


class MediaJobCreate(MediaJobBase):
    idempotency_key: Optional[str] = Field(None, max_length=255)


class MediaJobUpdate(BaseModel):
    status: Optional[str] = None
    progress: Optional[int] = Field(None, ge=0, le=100)
    error_message: Optional[str] = None
    result_payload: Optional[dict] = None


class MediaJobRead(MediaJobBase):
    id: int
    user_id: int
    status: str
    progress: int
    error_message: Optional[str] = None
    result_payload: Optional[dict] = None
    retry_count: int
    max_retries: int
    idempotency_key: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Provider capabilities
# ---------------------------------------------------------------------------


class ProviderCapabilityRead(BaseModel):
    id: str
    name: str
    text_generation: bool = False
    streaming_text: bool = False
    speech_to_text: bool = False
    streaming_speech_to_text: bool = False
    text_to_speech: bool = False
    streaming_text_to_speech: bool = False
    realtime_voice: bool = False
    video_generation: bool = False
    image_generation: bool = False
    audio_generation: bool = False
    configured: bool = False


class ProviderCapabilitiesRead(BaseModel):
    providers: List[ProviderCapabilityRead]
    generated_at: datetime
