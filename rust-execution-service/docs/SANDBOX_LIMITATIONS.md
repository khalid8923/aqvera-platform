# AQVERA Execution Service — Sandbox Isolation Guarantees & Remaining Risks

## What Docker provides (applied restrictions)

The Docker sandbox adapter applies the following restrictions on every execution
container:

| Restriction | Implementation |
|-------------|----------------|
| Non-root execution user | `-u 65534:65534` |
| No network access | `--network none` |
| No privileged containers | No `--privileged` flag |
| Drop all Linux capabilities | `--cap-drop ALL` |
| no-new-privileges | `--security-opt no-new-privileges` |
| Read-only root filesystem | `--read-only` |
| Explicit writable tmpfs only | `--tmpfs /tmp:rw,noexec,nosuid,size=16m` |
| CPU limits | `--cpus 0.5` (configurable) |
| Memory limits | `--memory 256m` (configurable) |
| Process-count limits | `--pids-limit 64` (configurable) |
| File-size limits | Output truncation at 32 KiB stdout/stderr |
| Execution timeout | Docker kill on timeout + `timeout` enforcement |
| Output-size limits | Truncation at configured max |
| Strict job isolation | One container per job, `--rm` auto-remove |
| Automatic cleanup | `--rm` + explicit `docker rm -f` on abnormal termination |
| No AQVERA secrets | No env vars passed; no secret mounting |
| No host filesystem beyond temp files | No host mounts except tmpfs |
| No Docker socket inside container | `/var/run/docker.sock` never mounted |
| No access to other workspaces | Isolated tmpfs per job |

## What Docker does NOT provide (remaining risks)

**A basic Docker container is NOT a fully hardened production sandbox.**
The following kernel/runtime risks remain:

1. **Shared host kernel** — Containers share the host kernel. A kernel exploit
   (container escape) could compromise the host and other containers.
2. **Side-channel attacks** — Spectre, Meltdown, cache-timing, and other
   microarchitectural side channels cross container boundaries.
3. **Docker daemon attack surface** — The Docker daemon runs as root on the host.
4. **Syscall surface** — seccomp/AppArmor reduce but do not eliminate the syscall
   surface available to containers.
5. **No hardware-enforced isolation** — Unlike gVisor (user-space kernel) or
   microVMs (KVM virtualization), Docker relies on namespaces/cgroups only.

## Recommended production hardening

For public deployment, move execution to a **separately isolated execution host**
and consider a stronger isolation backend:

- **gVisor** (`runsc` runtime): user-space kernel, intercepts syscalls, reduces
  host kernel attack surface.
- **Kata Containers / microVM**: hardware-enforced isolation via KVM, each
  sandbox runs in its own lightweight VM.

The `SandboxRuntime` trait in `src/sandbox/mod.rs` is designed so a stronger
backend can be introduced later by implementing the trait. Do not claim support
for gVisor or microVM unless installed and verified.

## Fail-closed behavior

If the Docker daemon is unavailable, or no allow-listed image is installed locally,
the execution service reports the runtime as unavailable and rejects execution.
It never silently falls back to host execution.
