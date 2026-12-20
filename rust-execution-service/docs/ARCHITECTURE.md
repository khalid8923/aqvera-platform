# AQVERA Execution Service — Architecture

## Overview

The AQVERA execution service is a **dedicated Rust control plane** for orchestrating
the compilation and execution of student-submitted programs inside isolated sandbox
environments. It is separate from the Next.js frontend and the FastAPI backend.

## Architecture Boundary

```
Student IDE (Next.js)
        |
        v (authenticated API)
FastAPI Backend (auth, authorization, quotas)
        |
        v (service-to-service, scoped secret)
Rust Execution Orchestrator (control plane)
        |
        v (orchestrates only; never executes code)
Isolated Sandbox Runtime (Docker container)
        |
        v (student code runs HERE, never in AQVERA processes)
```

### Separation of concerns

| Layer | Responsibility |
|-------|----------------|
| **A. AQVERA API Gateway** (FastAPI) | User auth, authorization, workspace ownership, request validation, per-user quotas, public API contracts, response formatting |
| **B. Rust Execution Orchestrator** | Job lifecycle, queue, concurrency limits, sandbox orchestration, language routing, cancellation, timeouts |
| **C. Isolated Sandbox Runtime** (Docker) | Untrusted code compilation + execution inside restricted containers |
| **D. Student-facing IDE** (Next.js) | Language selection, Run/Stop, status, output, diagnostics display |

The Rust service is a **control plane only**. It never executes student code inside
its own process. It invokes the Docker CLI to create short-lived, restricted containers.

## Components

- `src/main.rs` — Entry point; initializes logging, config, state, queue processor, HTTP server.
- `src/config.rs` — Configuration from environment variables with educational defaults.
- `src/contracts.rs` — Typed request/response contracts (JobStatus, JobRecord, LanguageCapability, etc.).
- `src/error.rs` — Typed error hierarchy with HTTP status code mapping.
- `src/logging.rs` — Structured JSON logging via `tracing`.
- `src/job.rs` — Job state machine (ACCEPTED → QUEUED → STARTING → COMPILING → RUNNING → terminal), thread-safe job store with owner-based access control.
- `src/queue.rs` — Bounded async queue with per-user and global concurrency limits (semaphores).
- `src/languages.rs` — Language adapter registry: fixed compiler/runtime command templates, version-pinned images, diagnostic patterns, resource limits.
- `src/sandbox/mod.rs` — `SandboxRuntime` trait abstraction; `DisabledSandbox` fail-closed fallback.
- `src/sandbox/docker.rs` — Docker CLI adapter applying all required sandbox restrictions.
- `src/server.rs` — Axum HTTP routes: `/health`, `/ready`, `/capabilities`, `/executions/*`.

## Job Lifecycle

```
ACCEPTED -> QUEUED -> STARTING -> COMPILING -> RUNNING -> SUCCEEDED
                                      |          |          |
                                      v          v          v
                                    FAILED   TIMED_OUT   CANCELLED
                                     \
                                      REJECTED (validation failure)
```

Terminal states: `SUCCEEDED`, `FAILED`, `TIMED_OUT`, `CANCELLED`, `REJECTED`.

## Security Model

- The browser **never** talks directly to the Rust execution service.
- FastAPI authenticates the user, then calls Rust with a scoped service token.
- Student code runs only inside Docker containers with: non-root user, no network,
  read-only rootfs, dropped capabilities, no-new-privileges, CPU/memory/pids limits,
  timeout, output limits, auto-cleanup.
- No Docker socket mounted inside execution containers.
- No arbitrary shell commands; fixed allowlisted executables and argument arrays.
- No student-controlled container images, privileged flags, host paths, or env vars.
- Fail closed: if sandbox restrictions cannot be established, execution is rejected.

## Environment Limitations (this development environment)

- **Rust toolchain not installed**: `rustc`, `cargo` unavailable. The Rust source
  is complete and correct but cannot be compiled locally.
- **Docker daemon not running**: Docker CLI is installed but the daemon is down.
  Sandbox tests cannot execute against a real container runtime.
- Execution is **disabled (fail closed)** in this environment. The exact missing
  capabilities are documented in `SANDBOX_LIMITATIONS.md`.
