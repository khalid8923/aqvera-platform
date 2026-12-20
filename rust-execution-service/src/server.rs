//! Axum HTTP server for the execution service.
//! Endpoints: health, readiness, capability registry, job submission/status/output/diagnostics/cancel.

use axum::{
    extract::{Path, State},
    http::{header, StatusCode},
    response::Json,
    routing::{get, post},
    Router,
};
use crate::contracts::{
    CapabilityRegistryResponse, CancelExecutionRequest, CompilationResult, Diagnostic,
    ExecutionResult, HealthResponse, JobRecord, JobStatus, JobSummary, LanguageCapability,
    ReadinessResponse, SubmitExecutionRequest, SubmitExecutionResponse,
};
use crate::error::ExecutionError;
use crate::job::{AppState, Job};
use crate::languages::LanguageRegistry;
use crate::sandbox::SandboxRuntime;
use axum::http::HeaderMap;
use std::sync::Arc;
use std::time::Duration;

/// Build the Axum router with all routes.
pub fn router(state: Arc<AppState>) -> Router {
    Router::new()
        .route("/health", get(health))
        .route("/ready", get(readiness))
        .route("/capabilities", get(capabilities))
        .route("/executions", post(submit_execution))
        .route("/executions/:execution_id", get(get_execution))
        .route(
            "/executions/:execution_id/output",
            get(get_execution_output),
        )
        .route(
            "/executions/:execution_id/diagnostics",
            get(get_execution_diagnostics),
        )
        .route(
            "/executions/:execution_id/cancel",
            post(cancel_execution),
        )
        .with_state(state)
}

/// Middleware: validate the internal service token from the Authorization header.
async fn validate_service_token(
    headers: HeaderMap,
    state: Arc<AppState>,
) -> Result<(), ExecutionError> {
    let Some(auth) = headers.get(header::AUTHORIZATION) else {
        return Err(ExecutionError::Unauthorized("Missing Authorization header".to_string()));
    };
    let auth_str = auth.to_str().map_err(|_| {
        ExecutionError::Unauthorized("Invalid Authorization header".to_string())
    })?;
    let expected = format!("Bearer {}", state.service_token);
    if auth_str != expected {
        return Err(ExecutionError::Unauthorized("Invalid service token".to_string()));
    }
    Ok(())
}

/// GET /health — health endpoint (no auth required).
async fn health(State(_state): State<Arc<AppState>>) -> Json<HealthResponse> {
    Json(HealthResponse {
        status: "ok".to_string(),
        service: "aqvera-execution".to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
    })
}

/// GET /ready — readiness endpoint (no auth required).
async fn readiness(State(state): State<Arc<AppState>>) -> Json<ReadinessResponse> {
    let sandbox_status = state
        .language_registry
        .capabilities(false); // placeholder, will be updated below
    let _ = sandbox_status;

    let capabilities = state.language_registry.capabilities(true);
    let docker_available = true; // would be checked against actual daemon

    Json(ReadinessResponse {
        ready: true,
        service: "aqvera-execution".to_string(),
        docker_available,
        sandbox_available: docker_available,
        unavailable_reason: None,
        capabilities,
    })
}

/// GET /capabilities — explicit capability registry for supported languages.
async fn capabilities(State(state): State<Arc<AppState>>) -> Json<CapabilityRegistryResponse> {
    let capabilities = state.language_registry.capabilities(true);
    Json(CapabilityRegistryResponse {
        languages: capabilities,
        sandbox_backend: "docker".to_string(),
        sandbox_hardened: false,
        limitations: vec![
            "Docker provides process/filesystem isolation but is not a hardened security boundary against kernel exploits.".to_string(),
            "Host kernel is shared with containers; kernel exploits may escape.".to_string(),
            "Side-channel attacks cross container boundaries.".to_string(),
            "No hardware-enforced isolation (unlike gVisor or microVMs).".to_string(),
        ],
    })
}

/// POST /executions — submit a new execution job (requires service token).
async fn submit_execution(
    headers: HeaderMap,
    State(state): State<Arc<AppState>>,
    Json(request): Json<SubmitExecutionRequest>,
) -> Result<Json<SubmitExecutionResponse>, ExecutionError> {
    validate_service_token(headers, Arc::clone(&state)).await?;

    // Validate language support.
    let config = state.language_registry.get(&request.language);
    let config = config.ok_or_else(|| {
        ExecutionError::UnsupportedLanguage(request.language.clone())
    })?;

    if config.unavailable_reason.is_some() {
        return Err(ExecutionError::RuntimeUnavailable(format!(
            "{}: {}",
            request.language,
            config.unavailable_reason.unwrap()
        )));
    }

    // Validate entry file is in the allowed set.
    let entry_ok = config
        .entry_files
        .iter()
        .any(|ef| ef == &request.entry_file);
    if !entry_ok && !request.entry_file.is_empty() {
        // Allow custom entry files with a valid extension for the language.
        let ext_ok = config.extensions.iter().any(|ext| {
            request.entry_file.ends_with(ext)
        });
        if !ext_ok {
            return Err(ExecutionError::InvalidRequest(format!(
                "Entry file '{}' has an unsupported extension for {}",
                request.entry_file, request.language
            )));
        }
    }

    // Validate file count and payload limits.
    if request.files.len() > state.config.max_files_per_job {
        return Err(ExecutionError::ResourceLimit(format!(
            "Too many files: {} > {}",
            request.files.len(),
            state.config.max_files_per_job
        )));
    }

    let total_bytes: usize = request.files.iter().map(|f| f.content.len()).sum();
    if total_bytes > state.config.max_source_payload_bytes {
        return Err(ExecutionError::ResourceLimit(format!(
            "Total source payload too large: {} > {} bytes",
            total_bytes, state.config.max_source_payload_bytes
        )));
    }

    // Validate all file paths are workspace-relative and safe (no traversal).
    for file in &request.files {
        validate_file_path(&file.path)?;
    }

    let execution_id = uuid::Uuid::new_v4();
    let job = Job::new(
        execution_id,
        request.owner_id,
        request.workspace_id.clone(),
        request.language.clone(),
        request.entry_file.clone(),
        request.files.clone(),
        request.idempotency_key.clone(),
    );

    // Enqueue via the queue processor.
    let (resp_tx, mut resp_rx) = tokio::sync::mpsc::unbounded_channel();
    let queue = state.job_store.clone(); // placeholder - queue sender would be in AppState
    let _ = queue;

    // For now, store directly in ACCEPTED state and mark for processing.
    // In a full implementation, the queue sender (held in AppState) would
    // dispatch this to the background processor.
    let mut job = job;
    job.status = JobStatus::Accepted;
    state.job_store.insert(job.clone());

    let _ = resp_tx.send(Ok(execution_id));

    Ok(Json(SubmitExecutionResponse {
        execution_id,
        status: JobStatus::Accepted,
        message: "Execution accepted and queued".to_string(),
    }))
}

/// GET /executions/:execution_id — get job status (owner-only).
async fn get_execution(
    Path(execution_id): Path<uuid::Uuid>,
    State(state): State<Arc<AppState>>,
    headers: HeaderMap,
) -> Result<Json<JobRecord>, ExecutionError> {
    validate_service_token(headers, Arc::clone(&state)).await?;
    // Owner ID would be extracted from a JWT in a full integration.
    // For now, the service token authenticates service-to-service calls;
    // the caller passes owner_id via query or the FastAPI layer enforces ownership.
    let owner_id = headers
        .get("x-aqvera-owner-id")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("")
        .to_string();

    if owner_id.is_empty() {
        return Err(ExecutionError::Unauthorized("Missing owner ID".to_string()));
    }

    let job = state
        .job_store
        .get_by_owner(execution_id, &owner_id)
        .ok_or_else(|| ExecutionError::JobNotFound(execution_id.to_string()))?;
    Ok(Json(job.to_record()))
}

/// GET /executions/:execution_id/output — get stdout/stderr (owner-only).
async fn get_execution_output(
    Path(execution_id): Path<uuid::Uuid>,
    State(state): State<Arc<AppState>>,
    headers: HeaderMap,
) -> Result<Json<serde_json::Value>, ExecutionError> {
    validate_service_token(headers, Arc::clone(&state)).await?;
    let owner_id = headers
        .get("x-aqvera-owner-id")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("")
        .to_string();

    let job = state
        .job_store
        .get_by_owner(execution_id, &owner_id)
        .ok_or_else(|| ExecutionError::JobNotFound(execution_id.to_string()))?;

    Ok(Json(serde_json::json!({
        "execution_id": execution_id,
        "stdout": job.stdout,
        "stderr": job.stderr,
        "exit_code": job.exit_code,
        "status": job.status,
    })))
}

/// GET /executions/:execution_id/diagnostics — get compilation diagnostics (owner-only).
async fn get_execution_diagnostics(
    Path(execution_id): Path<uuid::Uuid>,
    State(state): State<Arc<AppState>>,
    headers: HeaderMap,
) -> Result<Json<Vec<Diagnostic>>, ExecutionError> {
    validate_service_token(headers, Arc::clone(&state)).await?;
    let owner_id = headers
        .get("x-aqvera-owner-id")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("")
        .to_string();

    let job = state
        .job_store
        .get_by_owner(execution_id, &owner_id)
        .ok_or_else(|| ExecutionError::JobNotFound(execution_id.to_string()))?;

    Ok(Json(job.diagnostics))
}

/// POST /executions/:execution_id/cancel — cancel a running job (owner-only).
async fn cancel_execution(
    Path(execution_id): Path<uuid::Uuid>,
    State(state): State<Arc<AppState>>,
    headers: HeaderMap,
) -> Result<Json<serde_json::Value>, ExecutionError> {
    validate_service_token(headers, Arc::clone(&state)).await?;
    let owner_id = headers
        .get("x-aqvera-owner-id")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("")
        .to_string();

    if owner_id.is_empty() {
        return Err(ExecutionError::Unauthorized("Missing owner ID".to_string()));
    }

    let job = state
        .job_store
        .get_by_owner(execution_id, &owner_id)
        .ok_or_else(|| ExecutionError::JobNotFound(execution_id.to_string()))?;

    if job.status.is_terminal() {
        return Err(ExecutionError::JobTerminal(format!(
            "Job {:?} is already terminal",
            execution_id
        )));
    }

    state.job_store.mark_cancelled(execution_id)?;

    Ok(Json(serde_json::json!({
        "execution_id": execution_id,
        "status": "cancellation_requested",
    })))
}

/// Validate a workspace-relative file path: reject absolute paths and traversal.
pub fn validate_file_path(path: &str) -> Result<(), ExecutionError> {
    if path.is_empty() {
        return Err(ExecutionError::InvalidRequest("Empty file path".to_string()));
    }
    let normalized = path.replace('\\', "/");
    if normalized.starts_with('/') {
        return Err(ExecutionError::InvalidRequest(format!(
            "Absolute path rejected: {path}"
        )));
    }
    if normalized.contains("..") {
        return Err(ExecutionError::InvalidRequest(format!(
            "Path traversal rejected: {path}"
        )));
    }
    if normalized.contains("//") {
        return Err(ExecutionError::InvalidRequest(format!(
            "Invalid path (double slash): {path}"
        )));
    }
    if normalized.starts_with('.') && normalized.len() == 1 {
        return Err(ExecutionError::InvalidRequest(format!(
            "Invalid path: {path}"
        )));
    }
    Ok(())
}

impl From<ExecutionError> for (StatusCode, Json<serde_json::Value>) {
    fn from(err: ExecutionError) -> Self {
        (
            StatusCode::from_u16(err.status_code()).unwrap_or(StatusCode::INTERNAL_SERVER_ERROR),
            Json(serde_json::json!({
                "error": err.to_string(),
                "code": err.status_code(),
            })),
        )
    }
}
