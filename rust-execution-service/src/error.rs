//! Error types for the AQVERA execution service.

use thiserror::Error;

#[derive(Error, Debug)]
pub enum ExecutionError {
    #[error("Service unavailable: {0}")]
    Unavailable(String),

    #[error("Invalid request: {0}")]
    InvalidRequest(String),

    #[error("Language not supported: {0}")]
    UnsupportedLanguage(String),

    #[error("Runtime unavailable for language: {0}")]
    RuntimeUnavailable(String),

    #[error("Job not found: {0}")]
    JobNotFound(String),

    #[error("Job already terminal: {0}")]
    JobTerminal(String),

    #[error("Unauthorized: {0}")]
    Unauthorized(String),

    #[error("Resource limit exceeded: {0}")]
    ResourceLimit(String),

    #[error("Queue full: {0}")]
    QueueFull(String),

    #[error("Sandbox error: {0}")]
    Sandbox(String),

    #[error("Compilation failed: {0}")]
    CompilationFailed(String),

    #[error("Execution failed: {0}")]
    ExecutionFailed(String),

    #[error("Timed out: {0}")]
    TimedOut(String),

    #[error("Cancelled: {0}")]
    Cancelled(String),

    #[error("Internal error: {0}")]
    Internal(String),

    #[error("Serialization error: {0}")]
    Serialization(#[from] serde_json::Error),
}

impl ExecutionError {
    pub fn status_code(&self) -> u16 {
        match self {
            ExecutionError::Unavailable(_) => 503,
            ExecutionError::InvalidRequest(_) => 400,
            ExecutionError::UnsupportedLanguage(_) => 400,
            ExecutionError::RuntimeUnavailable(_) => 503,
            ExecutionError::JobNotFound(_) => 404,
            ExecutionError::JobTerminal(_) => 409,
            ExecutionError::Unauthorized(_) => 401,
            ExecutionError::ResourceLimit(_) => 413,
            ExecutionError::QueueFull(_) => 429,
            ExecutionError::Sandbox(_) => 500,
            ExecutionError::CompilationFailed(_) => 422,
            ExecutionError::ExecutionFailed(_) => 422,
            ExecutionError::TimedOut(_) => 408,
            ExecutionError::Cancelled(_) => 409,
            ExecutionError::Internal(_) => 500,
            ExecutionError::Serialization(_) => 400,
        }
    }
}
