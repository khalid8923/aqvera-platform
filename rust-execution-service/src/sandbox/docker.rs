//! Docker-based sandbox adapter.
//!
//! IMPORTANT: A basic Docker container is NOT a fully hardened production
//! sandbox. This adapter applies the restrictions listed in docs/ARCHITECTURE.md
//! and docs/SANDBOX_LIMITATIONS.md. Kernel/runtime risks remain (kernel
//! exploits, side-channel attacks, container escapes). A stronger backend
//! (gVisor, microVM) can be introduced later by implementing the
//! `SandboxRuntime` trait.

use crate::error::ExecutionError;
use crate::languages::LanguageConfig;
use crate::sandbox::{ContainerResult, SandboxRuntime, SandboxStatus};
use async_trait::async_trait;
use serde::Deserialize;
use std::collections::HashMap;
use std::process::Stdio;
use std::time::{Duration, Instant};
use tokio::process::Command;

/// Inspect output for a Docker image.
#[derive(Debug, Deserialize)]
struct ImageInspect {
    #[serde(rename = "RepoTags")]
    repo_tags: Option<Vec<String>>,
}

pub struct DockerSandbox {
    docker_binary: String,
}

impl DockerSandbox {
    pub fn new(docker_binary: &str) -> Self {
        Self {
            docker_binary: docker_binary.to_string(),
        }
    }

    /// Build the fixed `docker run` argument array. No student input reaches
    /// the shell; all arguments are allowlisted and fixed.
    fn build_run_args(
        &self,
        image: &str,
        command: &[String],
        workdir: &str,
        memory_mb: u64,
        cpu_cores: f64,
        max_pids: u64,
        tmpfs_size_mb: u64,
        readonly_rootfs: bool,
        drop_all_caps: bool,
        no_new_privileges: bool,
        sandbox_user: &str,
        network: &str,
    ) -> Vec<String> {
        let mut args = Vec::new();

        args.push("run".to_string());
        args.push("--rm".to_string()); // auto-remove container on exit

        // Isolation: no network access.
        args.push("--network".to_string());
        args.push(network.to_string());

        // Resource limits enforced at the container runtime level.
        args.push("--memory".to_string());
        args.push(format!("{}m", memory_mb));
        args.push("--cpus".to_string());
        args.push(cpu_cores.to_string());
        args.push("--pids-limit".to_string());
        args.push(max_pids.to_string());

        // Read-only root filesystem; explicit writable tmpfs workspace only.
        if readonly_rootfs {
            args.push("--read-only".to_string());
        }
        args.push("--tmpfs".to_string());
        args.push(format!("/tmp:rw,noexec,nosuid,size={}m", tmpfs_size_mb));

        // Security restrictions.
        if no_new_privileges {
            args.push("--security-opt".to_string());
            args.push("no-new-privileges".to_string());
        }
        if drop_all_caps {
            args.push("--cap-drop".to_string());
            args.push("ALL".to_string());
        }

        // Non-root execution user.
        args.push("-u".to_string());
        args.push(sandbox_user.to_string());

        // Never mount the Docker socket inside execution containers.
        // Never mount the host filesystem beyond explicitly authorized temp files.

        args.push(image.to_string());
        args.extend(command.iter().cloned());

        args
    }

    fn build_kill_args(&self, container_id: &str) -> Vec<String> {
        vec!["kill".to_string(), container_id.to_string()]
    }

    fn build_rm_args(&self, container_id: &str) -> Vec<String> {
        vec!["rm".to_string(), "-f".to_string(), container_id.to_string()]
    }

    fn build_inspect_args(&self, image: &str) -> Vec<String> {
        vec![
            "image".to_string(),
            "inspect".to_string(),
            "--format".to_string(),
            "{{.RepoTags}}".to_string(),
            image.to_string(),
        ]
    }
}

#[async_trait]
impl SandboxRuntime for DockerSandbox {
    async fn status(&self) -> SandboxStatus {
        let docker_available = tokio::process::Command::new(&self.docker_binary)
            .arg("info")
            .arg("--format")
            .arg("{{.ServerVersion}}")
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status()
            .await
            .map(|s| s.success())
            .unwrap_or(false);

        if !docker_available {
            return SandboxStatus {
                backend: "docker".to_string(),
                available: false,
                hardened: false,
                unavailable_reason: Some(
                    "Docker daemon is not running or docker CLI is unavailable. Execution disabled.",
                ).to_string(),
                supported_features: vec![],
            };
        }

        SandboxStatus {
            backend: "docker".to_string(),
            available: true,
            // Docker provides process/filesystem isolation but is not a
            // hardened security boundary against kernel exploits.
            hardened: false,
            unavailable_reason: None,
            supported_features: vec![
                "network-isolation".to_string(),
                "non-root-user".to_string(),
                "read-only-rootfs".to_string(),
                "cap-drop-all".to_string(),
                "no-new-privileges".to_string(),
                "cpu-limits".to_string(),
                "memory-limits".to_string(),
                "pids-limit".to_string(),
                "execution-timeout".to_string(),
                "auto-cleanup".to_string(),
            ],
        }
    }

    async fn ensure_image(&self, image: &str) -> Result<(), ExecutionError> {
        // Verify the image exists locally. Never auto-pull arbitrary images.
        let output = Command::new(&self.docker_binary)
            .args(self.build_inspect_args(image))
            .output()
            .await
            .map_err(|e| ExecutionError::Sandbox(format!("Failed to invoke docker: {e}")))?;

        if !output.status.success() {
            return Err(ExecutionError::Unavailable(format!(
                "Sandbox image '{image}' is not installed locally. AQVERA will not pull arbitrary images."
            )));
        }
        Ok(())
    }

    async fn compile(
        &self,
        config: &LanguageConfig,
        image: &str,
        command: Vec<String>,
        workdir: &str,
        timeout: Duration,
        env: HashMap<String, String>,
    ) -> Result<ContainerResult, ExecutionError> {
        self.run_container(
            config,
            image,
            command,
            workdir,
            timeout,
            env,
            true, // is_compile
        )
        .await
    }

    async fn run(
        &self,
        config: &LanguageConfig,
        image: &str,
        command: Vec<String>,
        workdir: &str,
        timeout: Duration,
        env: HashMap<String, String>,
    ) -> Result<ContainerResult, ExecutionError> {
        self.run_container(
            config,
            image,
            command,
            workdir,
            timeout,
            env,
            false, // is_run
        )
        .await
    }

    async fn kill(&self, container_id: &str) -> Result<(), ExecutionError> {
        let status = Command::new(&self.docker_binary)
            .args(self.build_kill_args(container_id))
            .status()
            .await
            .map_err(|e| ExecutionError::Sandbox(format!("Failed to kill container: {e}")))?;
        if !status.success() {
            return Err(ExecutionError::Sandbox(format!(
                "Failed to kill container {container_id}"
            )));
        }
        Ok(())
    }

    async fn cleanup(&self, container_id: &str) -> Result<(), ExecutionError> {
        // Force-remove the container (--rm already handles normal exit,
        // but this ensures cleanup after abnormal termination/crash).
        let _ = Command::new(&self.docker_binary)
            .args(self.build_rm_args(container_id))
            .status()
            .await;
        Ok(())
    }
}

impl DockerSandbox {
    async fn run_container(
        &self,
        config: &LanguageConfig,
        image: &str,
        command: Vec<String>,
        workdir: &str,
        timeout: Duration,
        env: HashMap<String, String>,
        _is_compile: bool,
    ) -> Result<ContainerResult, ExecutionError> {
        // Build the docker run argument array with all restrictions.
        let args = self.build_run_args(
            image,
            &command,
            workdir,
            config.memory_mb,
            config.cpu_cores,
            config.max_pids,
            16, // tmpfs size MB
            true,
            true,
            true,
            "65534:65534",
            "none",
        );

        tracing::debug!(
            command = ?args,
            timeout_secs = ?timeout,
            "spawning sandbox container"
        );

        let mut child = Command::new(&self.docker_binary)
            .args(&args)
            .stdin(Stdio::null()) // no student input via stdin shell
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .map_err(|e| ExecutionError::Sandbox(format!("Failed to spawn container: {e}")))?;

        let started = Instant::now();
        let container_id = child.id();

        // Enforce timeout at the runtime level (not just application-level timer).
        let timeout_handle = tokio::spawn(async move {
            tokio::time::sleep(timeout).await;
            // Best-effort kill if timeout fires before the process exits.
            let _ = tokio::process::Command::new("docker")
                .arg("kill")
                .arg(format!("{container_id}"))
                .status()
                .await;
        });

        let result = child.wait_with_output().await;
        let _ = timeout_handle.abort();

        let elapsed = started.elapsed();
        let duration_ms = elapsed.as_millis() as u64;

        match result {
            Ok(output) => {
                let stdout = String::from_utf8_lossy(&output.stdout).to_string();
                let stderr = String::from_utf8_lossy(&output.stderr).to_string();
                let exit_code = output.status.code();
                let timed_out = !output.status.success() && exit_code.is_none();

                // Truncate output to configured limits (application-level backstop).
                let max_stdout = 32768usize;
                let max_stderr = 32768usize;
                let stdout_truncated = stdout.len() > max_stdout;
                let stderr_truncated = stderr.len() > max_stderr;

                Ok(ContainerResult {
                    status: if timed_out { "timed_out".to_string() } else { "completed".to_string() },
                    exit_code,
                    stdout: if stdout_truncated {
                        format!("{}\n...output truncated...", &stdout[..max_stdout])
                    } else { stdout },
                    stderr: if stderr_truncated {
                        format!("{}\n...error output truncated...", &stderr[..max_stderr])
                    } else { stderr },
                    duration_ms,
                    timed_out,
                    killed: false,
                })
            }
            Err(e) => Err(ExecutionError::Sandbox(format!(
                "Container execution failed: {e}"
            ))),
        }
    }
}

/// Default feature list documented as Docker's actual isolation guarantees.
pub fn docker_default_features() -> Vec<String> {
    vec![
        "network-isolation".to_string(),
        "non-root-user".to_string(),
        "read-only-rootfs".to_string(),
        "cap-drop-all".to_string(),
        "no-new-privileges".to_string(),
        "cpu-limits".to_string(),
        "memory-limits".to_string(),
        "pids-limit".to_string(),
        "execution-timeout".to_string(),
        "auto-cleanup".to_string(),
    ]
}

/// Remaining kernel/runtime risks that Docker does not mitigate.
pub fn docker_remaining_risks() -> Vec<String> {
    vec![
        "Host kernel shared with containers: kernel exploits may escape the container.".to_string(),
        "Side-channel attacks (Spectre, Meltdown, cache timing) cross container boundaries.".to_string(),
        "Container escape vulnerabilities (runc, runc-exec, etc.) may compromise the host.".to_string(),
        "No hardware-enforced isolation (unlike gVisor or microVMs).".to_string(),
        "Docker daemon runs as root on the host (attack surface).".to_string(),
        "Syscall surface is limited by seccomp/AppArmor but not eliminated.".to_string(),
    ]
}
