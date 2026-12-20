//! Unit tests for JobStatus and core contracts.
//! These tests exercise pure logic and do not require Docker or the daemon.

use aqvera_execution::contracts::JobStatus;

#[test]
fn job_status_terminal_states() {
    assert!(JobStatus::Succeeded.is_terminal());
    assert!(JobStatus::Failed.is_terminal());
    assert!(JobStatus::TimedOut.is_terminal());
    assert!(JobStatus::Cancelled.is_terminal());
    assert!(JobStatus::Rejected.is_terminal());
    assert!(!JobStatus::Accepted.is_terminal());
    assert!(!JobStatus::Queued.is_terminal());
    assert!(!JobStatus::Starting.is_terminal());
    assert!(!JobStatus::Compiling.is_terminal());
    assert!(!JobStatus::Running.is_terminal());
}

#[test]
fn job_status_active_states() {
    assert!(JobStatus::Accepted.is_active());
    assert!(JobStatus::Queued.is_active());
    assert!(JobStatus::Starting.is_active());
    assert!(JobStatus::Compiling.is_active());
    assert!(JobStatus::Running.is_active());
    assert!(!JobStatus::Succeeded.is_active());
    assert!(!JobStatus::Failed.is_active());
}

#[test]
fn job_status_serialization_uses_screaming_snake_case() {
    let json = serde_json::to_string(&JobStatus::TimedOut).unwrap();
    assert_eq!(json, "\"TIMED_OUT\"");
    let json = serde_json::to_string(&JobStatus::Compiling).unwrap();
    assert_eq!(json, "\"COMPILING\"");
}
