//! Unit tests for path validation (traversal rejection, absolute path rejection).
//! Pure logic — no Docker required.

use aqvera_execution::server::validate_file_path;

#[test]
fn safe_paths_are_accepted() {
    assert!(validate_file_path("main.py").is_ok());
    assert!(validate_file_path("src/main.py").is_ok());
    assert!(validate_file_path("folder/sub/file.cpp").is_ok());
}

#[test]
fn absolute_paths_are_rejected() {
    assert!(validate_file_path("/etc/passwd").is_err());
    assert!(validate_file_path("/tmp/evil").is_err());
    assert!(validate_file_path("C:\\Windows\\System32").is_err());
}

#[test]
fn traversal_attempts_are_rejected() {
    assert!(validate_file_path("../secret").is_err());
    assert!(validate_file_path("src/../../escape").is_err());
    assert!(validate_file_path("..\\..\\windows").is_err());
}

#[test]
fn double_slash_and_dot_are_rejected() {
    assert!(validate_file_path("src//main.py").is_err());
    assert!(validate_file_path(".").is_err());
}

#[test]
fn empty_path_is_rejected() {
    assert!(validate_file_path("").is_err());
}
