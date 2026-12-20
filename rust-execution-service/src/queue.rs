//! Bounded async execution queue with per-user and global concurrency limits.

use crate::error::ExecutionError;
use crate::job::{AppState, Job, JobStatus};
use std::sync::Arc;
use tokio::sync::{mpsc, Semaphore};
use uuid::Uuid;

/// Commands that can be enqueued for the job processor.
pub enum QueueCommand {
    Submit {
        job: Job,
        resp_tx: mpsc::UnboundedSender<Result<Uuid, ExecutionError>>,
    },
    Cancel {
        execution_id: Uuid,
        owner_id: String,
        resp_tx: mpsc::UnboundedSender<Result<(), ExecutionError>>,
    },
}

/// Bounded queue processor.
pub struct ExecutionQueue {
    state: Arc<AppState>,
    command_rx: mpsc::UnboundedReceiver<QueueCommand>,
    command_tx: mpsc::UnboundedSender<QueueCommand>,
    user_semaphore: Semaphore,
    global_semaphore: Semaphore,
}

impl ExecutionQueue {
    pub fn new(state: Arc<AppState>) -> Self {
        let (tx, rx) = mpsc::unbounded_channel();
        let max_per_user = state.config.max_concurrent_jobs_per_user;
        let max_global = state.config.max_global_concurrent_jobs;
        Self {
            state,
            command_rx: rx,
            command_tx: tx,
            user_semaphore: Semaphore::new(max_per_user),
            global_semaphore: Semaphore::new(max_global),
        }
    }

    pub fn sender(&self) -> mpsc::UnboundedSender<QueueCommand> {
        self.command_tx.clone()
    }

    pub async fn run(mut self) {
        tracing::info!("execution queue started");
        while let Some(cmd) = self.command_rx.recv().await {
            match cmd {
                QueueCommand::Submit { job, resp_tx } => {
                    let result = self.handle_submit(job).await;
                    let _ = resp_tx.send(result);
                }
                QueueCommand::Cancel {
                    execution_id,
                    owner_id,
                    resp_tx,
                } => {
                    let result = self.handle_cancel(execution_id, &owner_id).await;
                    let _ = resp_tx.send(result);
                }
            }
        }
    }

    async fn handle_submit(&mut self, job: Job) -> Result<Uuid, ExecutionError> {
        let id = job.execution_id;
        let owner = job.owner_id.clone();

        // Idempotency: if a key was provided and a job exists, return it.
        if let Some(key) = &job.idempotency_key {
            if let Some(existing) = self.state.job_store.find_by_idempotency(key) {
                return Ok(existing.execution_id);
            }
        }

        // Check global concurrency limit before queuing.
        let global_permit = match self.global_semaphore.try_acquire() {
            Ok(p) => p,
            Err(_) => {
                return Err(ExecutionError::QueueFull(
                    "Global concurrent job limit reached".to_string(),
                ));
            }
        };

        // Check per-user concurrency limit.
        let active = self.state.job_store.count_active_by_owner(&owner);
        if active >= self.state.config.max_concurrent_jobs_per_user {
            drop(global_permit);
            return Err(ExecutionError::QueueFull(format!(
                "Per-user concurrent job limit ({}) reached",
                self.state.config.max_concurrent_jobs_per_user
            )));
        }

        let user_permit = match self.user_semaphore.try_acquire() {
            Ok(p) => p,
            Err(_) => {
                drop(global_permit);
                return Err(ExecutionError::QueueFull(format!(
                    "Per-user concurrent job limit ({}) reached",
                    self.state.config.max_concurrent_jobs_per_user
                )));
            }
        };

        // Store the job in QUEUED state.
        let mut job = job;
        job.status = JobStatus::Queued;
        self.state.job_store.insert(job.clone());

        // Release permits when the job reaches a terminal state.
        // (The job processor releases them on completion.)
        let _ = global_permit;
        let _ = user_permit;

        tracing::info!(
            execution_id = %id,
            owner = %owner,
            language = %job.language,
            "job queued"
        );

        Ok(id)
    }

    async fn handle_cancel(
        &self,
        execution_id: Uuid,
        owner_id: &str,
    ) -> Result<(), ExecutionError> {
        // Only the owner can cancel.
        let job = self.state.job_store.get_by_owner(execution_id, owner_id);
        match job {
            Some(j) if j.status.is_terminal() => {
                return Err(ExecutionError::JobTerminal(format!(
                    "Job {:?} is already terminal",
                    execution_id
                )));
            }
            Some(_) => {
                self.state.job_store.mark_cancelled(execution_id)?;
                tracing::info!(
                    execution_id = %execution_id,
                    owner = %owner_id,
                    "job cancellation requested"
                );
                Ok(())
            }
            None => Err(ExecutionError::JobNotFound(execution_id.to_string())),
        }
    }

    /// Acquire a per-user permit for job processing. Returns None if at limit.
    pub async fn acquire_user_permit(&self) -> Option<tokio::sync::SemaphorePermit<'_>> {
        self.user_semaphore.acquire().await.ok()
    }

    /// Acquire a global permit for job processing. Returns None if at limit.
    pub async fn acquire_global_permit(&self) -> Option<tokio::sync::SemaphorePermit<'_>> {
        self.global_semaphore.acquire().await.ok()
    }

    pub fn queue_size(&self) -> usize {
        self.command_rx.len()
    }
}
