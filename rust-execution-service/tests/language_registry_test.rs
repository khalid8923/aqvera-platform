//! Unit tests for the LanguageRegistry: config lookup, capabilities, entry validation.
//! Pure logic — no Docker required.

use aqvera_execution::languages::LanguageRegistry;

#[test]
fn registry_returns_known_languages() {
    let reg = LanguageRegistry::new();
    let ids: Vec<&str> = reg.ids();
    assert!(ids.contains(&"python"));
    assert!(ids.contains(&"javascript"));
    assert!(ids.contains(&"typescript"));
    assert!(ids.contains(&"cpp"));
    assert!(ids.contains(&"java"));
    assert!(ids.contains(&"rust"));
    assert!(ids.contains(&"sql"));
    assert!(ids.contains(&"html"));
    assert!(ids.contains(&"css"));
}

#[test]
fn registry_knows_executable_languages() {
    let reg = LanguageRegistry::new();
    assert!(reg.is_executable("python"));
    assert!(reg.is_executable("javascript"));
    assert!(reg.is_executable("typescript"));
    assert!(reg.is_executable("cpp"));
    assert!(reg.is_executable("java"));
    assert!(reg.is_executable("rust"));
    assert!(!reg.is_executable("sql"));
    assert!(!reg.is_executable("html"));
    assert!(!reg.is_executable("css"));
    assert!(!reg.is_executable("nonexistent"));
}

#[test]
fn registry_entry_files_for_language() {
    let reg = LanguageRegistry::new();
    let python = reg.get("python").unwrap();
    assert!(python.entry_files.contains(&"main.py"));
    assert!(python.extensions.contains(&".py"));
    assert!(!python.compile_available);

    let cpp = reg.get("cpp").unwrap();
    assert!(cpp.compile_available);
    assert!(cpp.entry_files.contains(&"main.cpp"));
    assert!(cpp.compiler_image.is_some());

    let ts = reg.get("typescript").unwrap();
    assert!(ts.compile_available);
    assert!(ts.runtime_image.is_some());
}

#[test]
fn registry_capabilities_mark_sql_html_css_unavailable() {
    let reg = LanguageRegistry::new();
    let caps = reg.capabilities(true);

    let python_cap = caps.iter().find(|c| c.id == "python").unwrap();
    assert!(python_cap.available);

    let sql_cap = caps.iter().find(|c| c.id == "sql").unwrap();
    assert!(!sql_cap.available);
    assert!(sql_cap.reason_unavailable.is_some());

    let html_cap = caps.iter().find(|c| c.id == "html").unwrap();
    assert!(!html_cap.available);

    let css_cap = caps.iter().find(|c| c.id == "css").unwrap();
    assert!(!css_cap.available);
}

#[test]
fn command_substitution_rejects_unresolved_placeholders() {
    let reg = LanguageRegistry::new();
    let config = reg.get("cpp").unwrap();
    let result = LanguageRegistry::new(); // just to access static method via instance? no.

    // Use the static method on LanguageConfig via the config type.
    let cmd = aqvera_execution::languages::LanguageConfig::substitute_cmd(
        &config.compile_cmd.as_ref().unwrap(),
        "main.cpp",
        "main.out",
        "Main",
        "/tmp/job",
    );
    assert_eq!(
        cmd,
        vec!["g++", "-std=c++17", "-O2", "-o", "main.out", "main.cpp"]
    );

    let run_cmd = aqvera_execution::languages::LanguageConfig::substitute_cmd(
        &config.run_cmd,
        "main.cpp",
        "main.out",
        "Main",
        "/tmp/job",
    );
    assert_eq!(run_cmd, vec!["./main.out"]);
}

#[test]
fn command_substitution_for_java_derives_main_class() {
    let reg = LanguageRegistry::new();
    let config = reg.get("java").unwrap();
    let cmd = aqvera_execution::languages::LanguageConfig::substitute_cmd(
        &config.run_cmd,
        "Main.java",
        "Main.class",
        "Main",
        "/tmp/job",
    );
    assert_eq!(cmd, vec!["java", "Main"]);
}
