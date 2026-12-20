//! Typed request and response contracts for the execution service.
//! These are shared (conceptually) with FastAPI and the frontend via JSON.

use serde::{Deserialize, Serialize};
use uuid::Uuid;
use chrono::{DateTime, Utc};

/// Lifecycle states for an execution job.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum JobStatus {
    Accepted,
    Queued,
    Starting,
    Compiling,
    Running,
    Succeeded,
    Failed,
    TimedOut,
    Cancelled,
    Rejected,
}

impl JobStatus {
    pub fn is_terminal(self) -> bool {
        matches!(
            self,
            JobStatus::Succeeded
                | JobStatus::Failed
                | JobStatus::TimedOut
                | JobStatus::Cancelled
                | JobStatus::Rejected
        )
    }

    pub fn is_active(self) -> bool {
        !self.is_terminal()
    }
}

/// A single source file submitted for execution.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FileEntry {
    /// Workspace-relative path (e.g. "src/main.py"). Must be safe (no traversal).
    pub path: String,
    /// File content.
    pub content: String,
}

/// Request to submit a new execution job.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SubmitExecutionRequest {
    /// Authenticated owner ID (set by FastAPI, not the client).
    pub owner_id: String,
    /// Project/workspace association.
    pub workspace_id: Option<String>,
    /// Language identifier.
    pub language: String,
    /// Entry file path (workspace-relative).
    pub entry_file: String,
    /// Authorized source files.
    pub files: Vec<FileEntry>,
    /// Optional idempotency key for idempotent submission.
    pub idempotency_key: Option<String>,
}

/// Response to a submission request.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SubmitExecutionResponse {
    pub execution_id: Uuid,
    pub status: JobStatus,
    pub message: String,
}

/// Compilation result for a job.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CompilationResult {
    pub status: String, // "ok" | "failed" | "skipped"
    pub exit_code: Option<i32>,
    pub stdout: String,
    pub stderr: String,
    pub diagnostics: Vec<Diagnostic>,
    pub duration_ms: Option<u64>,
}

/// Execution result for a job.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExecutionResult {
    pub status: String, // "ok" | "failed" | "timed_out" | "cancelled" | "skipped"
    pub exit_code: Option<i32>,
    pub stdout: String,
    pub stderr: String,
    pub duration_ms: Option<u64>,
    pub resource_usage: Option<ResourceUsage>,
}

/// Resource usage metadata where available.
#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct ResourceUsage {
    pub cpu_seconds: Option<f64>,
    pub memory_max_bytes: Option<u64>,
    pub max_rss_bytes: Option<u64>,
}

/// A single structured diagnostic.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Diagnostic {
    pub id: String,
    pub file_path: String,
    pub line: usize,
    pub column: usize,
    pub end_line: usize,
    pub end_column: usize,
    pub severity: DiagnosticSeverity,
    pub code: Option<String>,
    pub message: String,
    pub source: Option<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum DiagnosticSeverity {
    Error,
    Warning,
    Info,
    Hint,
}

/// Full job record returned on status retrieval.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct JobRecord {
    pub execution_id: Uuid,
    pub owner_id: String,
    pub workspace_id: Option<String>,
    pub language: String,
    pub entry_file: String,
    pub status: JobStatus,
    pub created_at: DateTime<Utc>,
    pub started_at: Option<DateTime<Utc>>,
    pub finished_at: Option<DateTime<Utc>>,
    pub compilation: Option<CompilationResult>,
    pub execution: Option<ExecutionResult>,
    pub exit_code: Option<i32>,
    pub stdout: String,
    pub stderr: String,
    pub diagnostics: Vec<Diagnostic>,
    pub resource_usage: Option<ResourceUsage>,
    pub error_message: Option<String>,
}

/// Summary of a job (for list views).
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct JobSummary {
    pub execution_id: Uuid,
    pub owner_id: String,
    pub language: String,
    pub entry_file: String,
    pub status: JobStatus,
    pub created_at: DateTime<Utc>,
    pub finished_at: Option<DateTime<Utc>>,
}

/// Cancellation request.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CancelExecutionRequest {
    pub execution_id: Uuid,
    pub owner_id: String,
}

/// Capability registry entry for a supported language.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LanguageCapability {
    pub id: String,
    pub name: String,
    pub available: bool,
    /// Whether the language can be executed server-side (false for SQL preview, HTML/CSS).
    pub is_executable: bool,
    pub extensions: Vec<String>,
    pub entry_files: Vec<String>,
    pub compile_available: bool,
    pub version_pinned_image: Option<String>,
    pub reason_unavailable: Option<String>,
}

/// Capability registry response.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CapabilityRegistryResponse {
    pub languages: Vec<LanguageCapability>,
    pub sandbox_backend: String,
    pub sandbox_hardened: bool,
    pub limitations: Vec<String>,
}

/// Health check response.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HealthResponse {
    pub status: String,
    pub service: String,
    pub version: String,
}

/// Readiness check response.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReadinessResponse {
    pub ready: bool,
    pub service: String,
    pub docker_available: bool,
    pub sandbox_available: bool,
    pub unavailable_reason: Option<String>,
    pub capabilities: Vec<LanguageCapability>,
}
