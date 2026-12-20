//! Sandbox runtime abstraction.
//! The execution service orchestrates sandbox creation/termination but never
//! executes student code inside its own process.

use crate::contracts::{CompilationResult, ExecutionResult, ResourceUsage};
use crate::error::ExecutionError;
use crate::languages::LanguageConfig;
use async_trait::async_trait;
use std::collections::HashMap;
use std::time::Duration;

/// Result of running a containerized command.
#[derive(Debug, Clone)]
pub struct ContainerResult {
    pub status: String,
    pub exit_code: Option<i32>,
    pub stdout: String,
    pub stderr: String,
    pub duration_ms: u64,
    pub timed_out: bool,
    pub killed: bool,
}

/// Capabilities and current status of the sandbox backend.
#[derive(Debug, Clone)]
pub struct SandboxStatus {
    pub backend: String,
    pub available: bool,
    pub hardened: bool,
    pub unavailable_reason: Option<String>,
    pub supported_features: Vec<String>,
}

/// Abstract sandbox runtime adapter.
#[async_trait]
pub trait SandboxRuntime: Send + Sync {
    /// Check whether the sandbox backend is available and hardened.
    async fn status(&self) -> SandboxStatus;

    /// Pull/verify a version-pinned image is present locally. Never pulls
    /// arbitrary images automatically.
    async fn ensure_image(&self, image: &str) -> Result<(), ExecutionError>;

    /// Run a compile command inside an isolated container.
    async fn compile(
        &self,
        config: &LanguageConfig,
        image: &str,
        command: Vec<String>,
        workdir: &str,
        timeout: Duration,
        env: HashMap<String, String>,
    ) -> Result<ContainerResult, ExecutionError>;

    /// Run the compiled program inside an isolated container.
    async fn run(
        &self,
        config: &LanguageConfig,
        image: &str,
        command: Vec<String>,
        workdir: &str,
        timeout: Duration,
        env: HashMap<String, String>,
    ) -> Result<ContainerResult, ExecutionError>;

    /// Cancel/kill a running container by job ID (kills the entire process tree).
    async fn kill(&self, container_id: &str) -> Result<(), ExecutionError>;

    /// Clean up a container and its associated resources.
    async fn cleanup(&self, container_id: &str) -> Result<(), ExecutionError>;
}

/// No-op sandbox used when no container runtime is available. Fails closed.
pub struct DisabledSandbox;

#[async_trait]
impl SandboxRuntime for DisabledSandbox {
    async fn status(&self) -> SandboxStatus {
        SandboxStatus {
            backend: "none".to_string(),
            available: false,
            hardened: false,
            unavailable_reason: Some(
                "No container runtime available. Execution is disabled (fail closed).",
            .to_string()),
            supported_features: vec![],
        }
    }

    async fn ensure_image(&self, _image: &str) -> Result<(), ExecutionError> {
        Err(ExecutionError::Unavailable(
            "No container runtime available".to_string(),
        ))
    }

    async fn compile(
        &self,
        _config: &LanguageConfig,
        _image: &str,
        _command: Vec<String>,
        _workdir: &str,
        _timeout: Duration,
        _env: HashMap<String, String>,
    ) -> Result<ContainerResult, ExecutionError> {
        Err(ExecutionError::Unavailable(
            "Sandbox runtime is not available".to_string(),
        ))
    }

    async fn run(
        &self,
        _config: &LanguageConfig,
        _image: &str,
        _command: Vec<String>,
        _workdir: &str,
        _timeout: Duration,
        _env: HashMap<String, String>,
    ) -> Result<ContainerResult, ExecutionError> {
        Err(ExecutionError::Unavailable(
            "Sandbox runtime is not available".to_string(),
        ))
    }

    async fn kill(&self, _container_id: &str) -> Result<(), ExecutionError> {
        Err(ExecutionError::Unavailable(
            "Sandbox runtime is not available".to_string(),
        ))
    }

    async fn cleanup(&self, _container_id: &str) -> Result<(), ExecutionError> {
        Ok(())
    }
}
