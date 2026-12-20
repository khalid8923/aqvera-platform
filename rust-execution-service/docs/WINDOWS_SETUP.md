# AQVERA Execution Service — Windows Local Development Setup

## Prerequisites

- **Docker Desktop** for Windows 11 (installed; verify with `docker --version`)
- **Rust toolchain** (NOT installed in this environment — must be installed)
  - Download: https://rustup.rs/ (rustup installer)
  - Verify: `rustc --version` and `cargo --version`
- **Python 3.14+** (for FastAPI backend) — already present
- **Git** — already present

## Environment checks (run before development)

```powershell
# Check Docker CLI
docker --version

# Check Docker daemon (must be running)
docker info

# Check Rust toolchain (must be installed)
rustc --version
cargo --version
```

If `docker info` fails with a pipe error, start Docker Desktop and wait for the
daemon to become ready. If `rustc`/`cargo` are not found, install the Rust
toolchain first.

## Running the Rust execution service

```powershell
# Clone/enter the service directory
cd D:\AQVERA\rust-execution-service

# Copy environment example
Copy-Item .env.example .env

# Edit .env to set AQVERA_EXECUTION_TOKEN (shared secret with FastAPI)

# Build (requires Rust toolchain)
cargo build

# Run tests (unit tests only; sandbox tests skipped without Docker daemon)
cargo test

# Run the service
cargo run
```

The service listens on `http://127.0.0.1:8080` by default.

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `AQVERA_EXECUTION_HOST` | `127.0.0.1` | Bind host |
| `AQVERA_EXECUTION_PORT` | `8080` | Bind port |
| `AQVERA_EXECUTION_TOKEN` | `dev-token-change-in-production` | Service-to-service auth token |
| `AQVERA_MAX_EXECUTION_SECONDS` | `30` | Max execution duration |
| `AQVERA_MAX_COMPILATION_SECONDS` | `60` | Max compilation duration |
| `AQVERA_MEMORY_MB` | `256` | Memory limit per container |
| `AQVERA_CPU_CORES` | `0.5` | CPU limit per container |
| `AQVERA_MAX_PIDS` | `64` | Process limit per container |
| `AQVERA_MAX_FILES_PER_JOB` | `16` | Max source files per job |
| `AQVERA_MAX_SOURCE_PAYLOAD_BYTES` | `65536` | Max total source bytes |
| `AQVERA_MAX_CONCURRENT_PER_USER` | `3` | Max concurrent jobs per student |
| `AQVERA_MAX_GLOBAL_CONCURRENT` | `20` | Max global concurrent jobs |
| `AQVERA_MAX_QUEUE_SIZE` | `100` | Max queued jobs |
| `AQVERA_DOCKER_BINARY` | `docker` | Path to docker CLI |

## Integration with FastAPI

Set these in the FastAPI backend environment:

| Variable | Description |
|----------|-------------|
| `AQVERA_EXECUTION_SERVICE_URL` | URL of the Rust service (default `http://127.0.0.1:8080`) |
| `AQVERA_EXECUTION_TOKEN` | Must match the Rust service token |

## CI / Test commands

```powershell
# Build
cargo build

# Run unit tests (no Docker required)
cargo test

# Clippy lint
cargo clippy -- -D warnings

# Format check
cargo fmt --check
```

## Known environment limitations (this machine)

1. **Rust toolchain not installed**: `cargo build`/`cargo test` cannot run.
   Install Rust via rustup before compiling or testing the service.
2. **Docker daemon not running**: Sandbox integration tests cannot execute.
   Start Docker Desktop before running Docker-dependent tests.
3. **Execution is disabled (fail closed)** until both Rust and Docker are available.
   The service will report runtimes as unavailable.

## Moving to production

For public deployment:
1. Provision a **separately isolated execution host** (not the web/application host).
2. Install a stronger isolation backend (gVisor or Kata Containers) and verify it.
3. Update `SANDBOX_LIMITATIONS.md` with the verified backend.
4. Rotate `AQVERA_EXECUTION_TOKEN` to a strong secret.
5. Never expose the raw execution service port publicly; FastAPI remains the
   sole entry point for students.
