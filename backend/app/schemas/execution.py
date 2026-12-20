"""Pydantic schemas for the execution API (FastAPI <-> Rust execution service <-> frontend)."""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class FileEntry(BaseModel):
    path: str = Field(..., description="Workspace-relative file path (e.g. src/main.py)")
    content: str = Field(..., description="File source content")


class ExecutionSubmitRequest(BaseModel):
    language: str = Field(..., description="Language identifier (python, javascript, typescript, cpp, java, rust)")
    entry_file: str = Field(..., description="Entry file path (workspace-relative)")
    files: List[FileEntry] = Field(default_factory=list, description="Authorized source files")
    workspace_id: Optional[str] = Field(None, description="Project/workspace association")
    idempotency_key: Optional[str] = Field(None, description="Idempotency key for duplicate submission detection")


class DiagnosticRead(BaseModel):
    id: str
    file_path: str
    line: int
    column: int
    end_line: int
    end_column: int
    severity: str  # error | warning | info | hint
    code: Optional[str] = None
    message: str
    source: Optional[str] = None


class CompilationResultRead(BaseModel):
    status: str
    exit_code: Optional[int] = None
    stdout: str
    stderr: str
    diagnostics: List[DiagnosticRead] = Field(default_factory=list)
    duration_ms: Optional[int] = None


class ResourceUsageRead(BaseModel):
    cpu_seconds: Optional[float] = None
    memory_max_bytes: Optional[int] = None
    max_rss_bytes: Optional[int] = None


class ExecutionResultRead(BaseModel):
    status: str
    exit_code: Optional[int] = None
    stdout: str
    stderr: str
    duration_ms: Optional[int] = None
    resource_usage: Optional[ResourceUsageRead] = None


class ExecutionJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_id: int
    workspace_id: Optional[str] = None
    language: str
    entry_file: str
    status: str
    created_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    exit_code: Optional[int] = None
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    diagnostics: Optional[List[DiagnosticRead]] = None
    resource_usage: Optional[ResourceUsageRead] = None
    error_message: Optional[str] = None


class ExecutionOutputRead(BaseModel):
    execution_id: str
    stdout: str
    stderr: str
    exit_code: Optional[int] = None
    status: str


class ExecutionCancelResponse(BaseModel):
    execution_id: str
    status: str


class LanguageCapabilityRead(BaseModel):
    id: str
    name: str
    available: bool
    # Emitted as camelCase `isExecutable` to match the IDE frontend contract.
    is_executable: bool = Field(alias="isExecutable")
    extensions: List[str]
    entry_files: List[str]
    compile_available: bool
    version_pinned_image: Optional[str] = None
    reason_unavailable: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True)


class CapabilityRegistryRead(BaseModel):
    languages: List[LanguageCapabilityRead]
    sandbox_backend: str
    sandbox_hardened: bool
    limitations: List[str]
