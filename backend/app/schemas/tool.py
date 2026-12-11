"""Schemas for specialized educational tools across all 6 academic domains."""

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ToolField(BaseModel):
    name: str
    label: str
    type: str  # code | text | textarea | number | select | multiselect | boolean | dataset | sql | json
    required: bool = False
    placeholder: Optional[str] = None
    options: Optional[List[dict]] = None
    default: Optional[Any] = None
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None
    rows: Optional[int] = None
    description: Optional[str] = None


class ToolCapability(BaseModel):
    id: str
    name: str
    description: str
    domain: str  # programming | statistics | mathematics | physics | chemistry | biology
    category: str
    difficulty: str = "core"  # core | advanced | expert
    fields: List[ToolField] = Field(default_factory=list)
    available: bool = True
    unavailable_reason: Optional[str] = None
    has_visualization: bool = False
    supports_save: bool = True
    requires_sandbox: bool = False


class ToolCatalogResponse(BaseModel):
    tools: List[ToolCapability]
    domains: List[dict]
    levels: List[str] = Field(default_factory=lambda: ["core", "advanced", "expert"])
    categories: List[dict]


class ToolExecuteRequest(BaseModel):
    tool_id: str
    input: dict[str, Any] = Field(default_factory=dict)
    conversation_id: Optional[int] = None


class ToolExecuteResponse(BaseModel):
    result_id: str
    tool_id: str
    status: str  # success | error | unavailable
    output: dict[str, Any]
    error_message: Optional[str] = None
    visualization_data: Optional[dict[str, Any]] = None
    available: bool
    unavailable_reason: Optional[str] = None
    execution_time_ms: Optional[float] = None
    persisted: bool = False


class ToolResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tool_id: str
    conversation_id: int
    input: Optional[dict[str, Any]] = None
    output: Optional[dict[str, Any]] = None
    status: str
    error_message: Optional[str] = None
    visualization_data: Optional[dict[str, Any]] = None
    created_at: datetime
