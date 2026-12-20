//! Execution job lifecycle and job store.
//! State machine: ACCEPTED -> QUEUED -> STARTING -> COMPILING -> RUNNING -> terminal.

use crate::contracts::{
    CompilationResult, Diagnostic, ExecutionResult, FileEntry, JobRecord, JobStatus,
    ResourceUsage,
};
use crate::error::ExecutionError;
use crate::languages::LanguageRegistry;
use std::collections::HashMap;
use std::sync::Arc;
use tokio::sync::{Mutex, RwLock};
use uuid::Uuid;
use chrono::{DateTime, Utc};

/// A tracked execution job in memory.
#[derive(Debug, Clone)]
pub struct Job {
    pub execution_id: Uuid,
    pub owner_id: String,
    pub workspace_id: Option<String>,
    pub language: String,
    pub entry_file: String,
    pub files: Vec<FileEntry>,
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
    /// Cancellation flag set by cancel requests.
    pub cancelled: bool,
    /// Idempotency key (if provided).
    pub idempotency_key: Option<String>,
}

impl Job {
    pub fn new(
        execution_id: Uuid,
        owner_id: String,
        workspace_id: Option<String>,
        language: String,
        entry_file: String,
        files: Vec<FileEntry>,
        idempotency_key: Option<String>,
    ) -> Self {
        let now = Utc::now();
        Self {
            execution_id,
            owner_id,
            workspace_id,
            language,
            entry_file,
            files,
            status: JobStatus::Accepted,
            created_at: now,
            started_at: None,
            finished_at: None,
            compilation: None,
            execution: None,
            exit_code: None,
            stdout: String::new(),
            stderr: String::new(),
            diagnostics: Vec::new(),
            resource_usage: None,
            error_message: None,
            cancelled: false,
            idempotency_key,
        }
    }

    pub fn to_record(&self) -> JobRecord {
        JobRecord {
            execution_id: self.execution_id,
            owner_id: self.owner_id.clone(),
            workspace_id: self.workspace_id.clone(),
            language: self.language.clone(),
            entry_file: self.entry_file.clone(),
            status: self.status,
            created_at: self.created_at,
            started_at: self.started_at,
            finished_at: self.finished_at,
            compilation: self.compilation.clone(),
            execution: self.execution.clone(),
            exit_code: self.exit_code,
            stdout: self.stdout.clone(),
            stderr: self.stderr.clone(),
            diagnostics: self.diagnostics.clone(),
            resource_usage: self.resource_usage.clone(),
            error_message: self.error_message.clone(),
        }
    }
}

/// Thread-safe job store with owner-based access control.
pub struct JobStore {
    jobs: RwLock<HashMap<Uuid, Job>>,
    /// Index by owner -> list of job IDs (for per-user lookups).
    by_owner: RwLock<HashMap<String, Vec<Uuid>>>,
    /// Index by idempotency key -> job ID.
    idempotency: RwLock<HashMap<String, Uuid>>,
}

impl JobStore {
    pub fn new() -> Self {
        Self {
            jobs: RwLock::new(HashMap::new()),
            by_owner: RwLock::new(HashMap::new()),
            idempotency: RwLock::new(HashMap::new()),
        }
    }

    pub fn insert(&self, job: Job) {
        let id = job.execution_id;
        let owner = job.owner_id.clone();
        let key = job.idempotency_key.clone();

        self.jobs.write().unwrap().insert(id, job);

        if let Some(key) = key {
            self.idempotency.write().unwrap().insert(key, id);
        }

        self.by_owner
            .write()
            .unwrap()
            .entry(owner)
            .or_default()
            .push(id);
    }

    pub fn get(&self, execution_id: Uuid) -> Option<Job> {
        self.jobs.read().unwrap().get(&execution_id).cloned()
    }

    /// Get a job only if it belongs to the given owner. Enforces cross-student
    /// authorization: one student cannot retrieve another student's job.
    pub fn get_by_owner(&self, execution_id: Uuid, owner_id: &str) -> Option<Job> {
        let jobs = self.jobs.read().unwrap();
        let job = jobs.get(&execution_id)?;
        if job.owner_id == owner_id {
            Some(job.clone())
        } else {
            None
        }
    }

    /// Find an existing job by idempotency key.
    pub fn find_by_idempotency(&self, key: &str) -> Option<Job> {
        let idempotency = self.idempotency.read().unwrap();
        let id = idempotency.get(key)?;
        self.jobs.read().unwrap().get(id).cloned()
    }

    pub fn list_by_owner(&self, owner_id: &str) -> Vec<Job> {
        let by_owner = self.by_owner.read().unwrap();
        let ids = by_owner.get(owner_id).cloned().unwrap_or_default();
        let jobs = self.jobs.read().unwrap();
        ids.iter()
            .filter_map(|id| jobs.get(id).cloned())
            .collect()
    }

    pub fn update<F>(&self, execution_id: Uuid, f: F) -> Result<(), ExecutionError>
    where
        F: FnOnce(&mut Job),
    {
        let mut jobs = self.jobs.write().unwrap();
        let job = jobs.get_mut(&execution_id).ok_or_else(|| {
            ExecutionError::JobNotFound(execution_id.to_string())
        })?;
        f(job);
        Ok(())
    }

    pub fn count_active_by_owner(&self, owner_id: &str) -> usize {
        let by_owner = self.by_owner.read().unwrap();
        let ids = match by_owner.get(owner_id) {
            Some(ids) => ids.clone(),
            None => return 0,
        };
        let jobs = self.jobs.read().unwrap();
        ids.iter()
            .filter_map(|id| jobs.get(id))
            .filter(|j| j.status.is_active())
            .count()
    }

    pub fn count_active_global(&self) -> usize {
        let jobs = self.jobs.read().unwrap();
        jobs.values().filter(|j| j.status.is_active()).count()
    }

    pub fn len(&self) -> usize {
        self.jobs.read().unwrap().len()
    }

    pub fn mark_cancelled(&self, execution_id: Uuid) -> Result<(), ExecutionError> {
        self.update(execution_id, |job| {
            job.cancelled = true;
        })
    }

    pub fn is_cancelled(&self, execution_id: Uuid) -> bool {
        self.jobs
            .read()
            .unwrap()
            .get(&execution_id)
            .map(|j| j.cancelled)
            .unwrap_or(false)
    }
}

impl Default for JobStore {
    fn default() -> Self {
        Self::new()
    }
}

/// Shared application state.
pub struct AppState {
    pub config: crate::config::Config,
    pub job_store: Arc<JobStore>,
    pub language_registry: Arc<LanguageRegistry>,
    pub service_token: String,
}

impl AppState {
    pub fn new(config: crate::config::Config) -> Self {
        Self {
            service_token: config.service_token.clone(),
            job_store: Arc::new(JobStore::new()),
            language_registry: Arc::new(LanguageRegistry::new()),
            config,
        }
    }
}
