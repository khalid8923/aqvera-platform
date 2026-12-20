//! Configuration for the execution service.
//! All limits are configurable via environment variables with educational defaults.

use serde::Deserialize;
use std::time::Duration;

#[derive(Debug, Clone, Deserialize)]
pub struct Config {
    pub host: String,
    pub port: u16,
    pub service_token: String,
    pub execution_service_url: String,

    // Resource limits (educational defaults)
    pub max_source_payload_bytes: usize,
    pub max_files_per_job: usize,
    pub max_execution_seconds: u64,
    pub max_compilation_seconds: u64,
    pub cpu_cores: f64,
    pub memory_mb: u64,
    pub max_pids: u64,
    pub max_stdout_bytes: usize,
    pub max_stderr_bytes: usize,
    pub max_concurrent_jobs_per_user: usize,
    pub max_global_concurrent_jobs: usize,
    pub max_queue_size: usize,

    // Sandbox
    pub docker_binary: String,
    pub sandbox_network: String,
    pub sandbox_user: String,
    pub sandbox_tmpfs_size_mb: u64,
    pub sandbox_readonly_rootfs: bool,
    pub sandbox_drop_all_caps: bool,
    pub sandbox_no_new_privileges: bool,
}

impl Config {
    pub fn from_env() -> Result<Self, Box<dyn std::error::Error + Send + Sync>> {
        Ok(Config {
            host: std::env::var("AQVERA_EXECUTION_HOST").unwrap_or_else(|_| "127.0.0.1".to_string()),
            port: std::env::var("AQVERA_EXECUTION_PORT")
                .unwrap_or_else(|_| "8080".to_string())
                .parse()?,
            service_token: std::env::var("AQVERA_EXECUTION_TOKEN")
                .unwrap_or_else(|_| "dev-token-change-in-production".to_string()),
            execution_service_url: std::env::var("AQVERA_EXECUTION_SERVICE_URL")
                .unwrap_or_else(|_| "http://127.0.0.1:8080".to_string()),

            max_source_payload_bytes: std::env::var("AQVERA_MAX_SOURCE_PAYLOAD_BYTES")
                .unwrap_or_else(|_| "65536".to_string())
                .parse()?, // 64 KiB
            max_files_per_job: std::env::var("AQVERA_MAX_FILES_PER_JOB")
                .unwrap_or_else(|_| "16".to_string())
                .parse()?,
            max_execution_seconds: std::env::var("AQVERA_MAX_EXECUTION_SECONDS")
                .unwrap_or_else(|_| "30".to_string())
                .parse()?,
            max_compilation_seconds: std::env::var("AQVERA_MAX_COMPILATION_SECONDS")
                .unwrap_or_else(|_| "60".to_string())
                .parse()?,
            cpu_cores: std::env::var("AQVERA_CPU_CORES")
                .unwrap_or_else(|_| "0.5".to_string())
                .parse()?,
            memory_mb: std::env::var("AQVERA_MEMORY_MB")
                .unwrap_or_else(|_| "256".to_string())
                .parse()?,
            max_pids: std::env::var("AQVERA_MAX_PIDS")
                .unwrap_or_else(|_| "64".to_string())
                .parse()?,
            max_stdout_bytes: std::env::var("AQVERA_MAX_STDOUT_BYTES")
                .unwrap_or_else(|_| "32768".to_string())
                .parse()?,
            max_stderr_bytes: std::env::var("AQVERA_MAX_STDERR_BYTES")
                .unwrap_or_else(|_| "32768".to_string())
                .parse()?,
            max_concurrent_jobs_per_user: std::env::var("AQVERA_MAX_CONCURRENT_PER_USER")
                .unwrap_or_else(|_| "3".to_string())
                .parse()?,
            max_global_concurrent_jobs: std::env::var("AQVERA_MAX_GLOBAL_CONCURRENT")
                .unwrap_or_else(|_| "20".to_string())
                .parse()?,
            max_queue_size: std::env::var("AQVERA_MAX_QUEUE_SIZE")
                .unwrap_or_else(|_| "100".to_string())
                .parse()?,

            docker_binary: std::env::var("AQVERA_DOCKER_BINARY")
                .unwrap_or_else(|_| "docker".to_string()),
            sandbox_network: std::env::var("AQVERA_SANDBOX_NETWORK")
                .unwrap_or_else(|_| "none".to_string()),
            sandbox_user: std::env::var("AQVERA_SANDBOX_USER")
                .unwrap_or_else(|_| "65534:65534".to_string()),
            sandbox_tmpfs_size_mb: std::env::var("AQVERA_SANDBOX_TMPFS_SIZE_MB")
                .unwrap_or_else(|_| "16".to_string())
                .parse()?,
            sandbox_readonly_rootfs: std::env::var("AQVERA_SANDBOX_READONLY_ROOTFS")
                .unwrap_or_else(|_| "true".to_string())
                .parse()?,
            sandbox_drop_all_caps: std::env::var("AQVERA_SANDBOX_DROP_ALL_CAPS")
                .unwrap_or_else(|_| "true".to_string())
                .parse()?,
            sandbox_no_new_privileges: std::env::var("AQVERA_SANDBOX_NO_NEW_PRIVILEGES")
                .unwrap_or_else(|_| "true".to_string())
                .parse()?,
        })
    }

    pub fn execution_timeout(&self) -> Duration {
        Duration::from_secs(self.max_execution_seconds)
    }

    pub fn compilation_timeout(&self) -> Duration {
        Duration::from_secs(self.max_compilation_seconds)
    }
}

impl Default for Config {
    fn default() -> Self {
        Self {
            host: "127.0.0.1".to_string(),
            port: 8080,
            service_token: "dev-token-change-in-production".to_string(),
            execution_service_url: "http://127.0.0.1:8080".to_string(),
            max_source_payload_bytes: 65536,
            max_files_per_job: 16,
            max_execution_seconds: 30,
            max_compilation_seconds: 60,
            cpu_cores: 0.5,
            memory_mb: 256,
            max_pids: 64,
            max_stdout_bytes: 32768,
            max_stderr_bytes: 32768,
            max_concurrent_jobs_per_user: 3,
            max_global_concurrent_jobs: 20,
            max_queue_size: 100,
            docker_binary: "docker".to_string(),
            sandbox_network: "none".to_string(),
            sandbox_user: "65534:65534".to_string(),
            sandbox_tmpfs_size_mb: 16,
            sandbox_readonly_rootfs: true,
            sandbox_drop_all_caps: true,
            sandbox_no_new_privileges: true,
        }
    }
}
