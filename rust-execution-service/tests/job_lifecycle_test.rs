//! Unit tests for the JobStore: owner isolation, idempotency, concurrency counts.
//! Pure logic — no Docker required.

use aqvera_execution::contracts::JobStatus;
use aqvera_execution::job::{Job, JobStore};
use uuid::Uuid;

fn make_job(id: Uuid, owner: &str) -> Job {
    Job::new(
        id,
        owner.to_string(),
        None,
        "python".to_string(),
        "main.py".to_string(),
        vec![],
        None,
    )
}

#[test]
fn job_store_insert_and_get() {
    let store = JobStore::new();
    let id = Uuid::new_v4();
    let job = make_job(id, "alice");
    store.insert(job.clone());
    let fetched = store.get(id).unwrap();
    assert_eq!(fetched.execution_id, id);
    assert_eq!(fetched.owner_id, "alice");
}

#[test]
fn job_store_owner_isolation() {
    let store = JobStore::new();
    let id = Uuid::new_v4();
    store.insert(make_job(id, "alice"));

    // Alice can retrieve her own job.
    assert!(store.get_by_owner(id, "alice").is_some());

    // Bob cannot retrieve Alice's job (cross-student authorization).
    assert!(store.get_by_owner(id, "bob").is_none());
    assert!(store.get_by_owner(Uuid::new_v4(), "alice").is_none());
}

#[test]
fn job_store_idempotency() {
    let store = JobStore::new();
    let id = Uuid::new_v4();
    let job = Job::new(
        id,
        "alice".to_string(),
        None,
        "python".to_string(),
        "main.py".to_string(),
        vec![],
        Some("idem-key-1".to_string()),
    );
    store.insert(job.clone());

    let found = store.find_by_idempotency("idem-key-1").unwrap();
    assert_eq!(found.execution_id, id);
    assert!(store.find_by_idempotency("unknown-key").is_none());
}

#[test]
fn job_store_list_by_owner() {
    let store = JobStore::new();
    store.insert(make_job(Uuid::new_v4(), "alice"));
    store.insert(make_job(Uuid::new_v4(), "alice"));
    store.insert(make_job(Uuid::new_v4(), "bob"));

    let alice_jobs = store.list_by_owner("alice");
    assert_eq!(alice_jobs.len(), 2);
    assert!(alice_jobs.iter().all(|j| j.owner_id == "alice"));

    let bob_jobs = store.list_by_owner("bob");
    assert_eq!(bob_jobs.len(), 1);
    assert_eq!(bob_jobs[0].owner_id, "bob");
}

#[test]
fn job_store_concurrency_counts() {
    let store = JobStore::new();
    // All active.
    store.insert(make_job(Uuid::new_v4(), "alice"));
    store.insert(make_job(Uuid::new_v4(), "alice"));
    store.insert(make_job(Uuid::new_v4(), "bob"));
    assert_eq!(store.count_active_by_owner("alice"), 2);
    assert_eq!(store.count_active_by_owner("bob"), 1);
    assert_eq!(store.count_active_global(), 3);

    // Mark one of alice's jobs as terminal by directly setting status via update.
    let alice_ids: Vec<Uuid> = store
        .list_by_owner("alice")
        .iter()
        .map(|j| j.execution_id)
        .collect();
    store
        .update(alice_ids[0], |j| j.status = JobStatus::Succeeded)
        .unwrap();

    assert_eq!(store.count_active_by_owner("alice"), 1);
    assert_eq!(store.count_active_global(), 2);
}

#[test]
fn job_store_mark_cancelled() {
    let store = JobStore::new();
    let id = Uuid::new_v4();
    store.insert(make_job(id, "alice"));
    assert!(!store.is_cancelled(id));
    store.mark_cancelled(id).unwrap();
    assert!(store.is_cancelled(id));
    assert!(store.is_cancelled(Uuid::new_v4()) == false);
}

#[test]
fn job_not_found_on_update() {
    let store = JobStore::new();
    let err = store
        .update(Uuid::new_v4(), |_j| {})
        .unwrap_err();
    assert!(matches!(err, aqvera_execution::error::ExecutionError::JobNotFound(_)));
}
