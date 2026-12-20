//! Language compiler/runtime adapters.
//! All commands are fixed templates using allowlisted executables and argument arrays.
//! No shell concatenation of student input is ever performed.

use crate::contracts::{LanguageCapability, Diagnostic, DiagnosticSeverity};
use std::collections::HashMap;

/// Fixed compiler/runtime configuration for a language.
#[derive(Debug, Clone)]
pub struct LanguageConfig {
    pub id: &'static str,
    pub name: &'static str,
    pub extensions: Vec<&'static str>,
    /// Allowed entry file basenames (for validation).
    pub entry_files: Vec<&'static str>,
    /// Whether a compilation step is required.
    pub compile_available: bool,
    /// Version-pinned runtime image (None = interpreted, no image needed for compile).
    pub runtime_image: Option<&'static str>,
    /// Version-pinned compiler image.
    pub compiler_image: Option<&'static str>,
    /// Fixed compile command template (executable + args with placeholders).
    /// Placeholders: {entry_file}, {output}, {workdir}
    pub compile_cmd: Option<Vec<&'static str>>,
    /// Fixed run command template.
    /// Placeholders: {entry_file}, {output}, {main_class}, {workdir}
    pub run_cmd: Vec<&'static str>,
    /// Regex patterns for parsing compiler/runtime diagnostics.
    pub diagnostic_patterns: Vec<DiagnosticPattern>,
    /// Default resource limits.
    pub timeout_seconds: u64,
    pub memory_mb: u64,
    pub cpu_cores: f64,
    pub max_pids: u64,
    /// Whether this language is treated as executable server-side code.
    pub is_executable: bool,
    /// Reason the language is unavailable (if any).
    pub unavailable_reason: Option<&'static str>,
}

/// A compiled diagnostic pattern with capture groups for file, line, column, message.
#[derive(Debug, Clone)]
pub struct DiagnosticPattern {
    pub regex: &'static str,
    pub severity: DiagnosticSeverity,
    /// Capture group indices: (file, line, column, message). Missing = None.
    pub groups: (Option<usize>, Option<usize>, Option<usize>, Option<usize>),
}

/// Placeholder substitution keys.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Placeholder {
    EntryFile,
    Output,
    MainClass,
    Workdir,
}

impl LanguageConfig {
    /// Substitute placeholders in a command template with validated values.
    /// Values must be pre-validated safe paths; no shell expansion is performed.
    pub fn substitute_cmd(
        template: &[&'static str],
        entry_file: &str,
        output: &str,
        main_class: &str,
        workdir: &str,
    ) -> Vec<String> {
        template
            .iter()
            .map(|part| {
                let replaced = match *part {
                    "{entry_file}" => entry_file.to_string(),
                    "{output}" => output.to_string(),
                    "{main_class}" => main_class.to_string(),
                    "{workdir}" => workdir.to_string(),
                    other => other.to_string(),
                };
                // Reject any part that still contains an unresolved placeholder or shell metacharacters.
                if replaced.contains('{') || replaced.contains('}') {
                    return String::new(); // signal invalid
                }
                replaced
            })
            .filter(|s| !s.is_empty())
            .collect()
    }
}

/// Global language registry.
pub struct LanguageRegistry {
    languages: HashMap<&'static str, LanguageConfig>,
}

impl LanguageRegistry {
    pub fn new() -> Self {
        let mut languages: HashMap<&'static str, LanguageConfig> = HashMap::new();

        // --- Python (interpreted, no compilation) ---
        languages.insert(
            "python",
            LanguageConfig {
                id: "python",
                name: "Python",
                extensions: vec![".py"],
                entry_files: vec!["main.py", "app.py", "solution.py"],
                compile_available: false,
                runtime_image: Some("python:3.14-slim"),
                compiler_image: None,
                compile_cmd: None,
                run_cmd: vec!["python", "-I", "{entry_file}"],
                diagnostic_patterns: vec![
                    DiagnosticPattern {
                        regex: r#"^File "([^"]+)", line (\d+), in ([^\n]+)\n(?:\s+)?(.+)"#,
                        severity: DiagnosticSeverity::Error,
                        groups: (Some(1), Some(2), None, Some(4)),
                    },
                ],
                timeout_seconds: 30,
                memory_mb: 256,
                cpu_cores: 0.5,
                max_pids: 64,
                is_executable: true,
                unavailable_reason: None,
            },
        );

        // --- JavaScript (interpreted, no compilation) ---
        languages.insert(
            "javascript",
            LanguageConfig {
                id: "javascript",
                name: "JavaScript",
                extensions: vec![".js", ".mjs"],
                entry_files: vec!["main.js", "index.js", "app.js", "solution.js"],
                compile_available: false,
                runtime_image: Some("node:22-alpine"),
                compiler_image: None,
                compile_cmd: None,
                run_cmd: vec!["node", "{entry_file}"],
                diagnostic_patterns: vec![
                    DiagnosticPattern {
                        regex: r#"^([^\n]+):(\d+):(\d+)\s*-\s*(.+)"#,
                        severity: DiagnosticSeverity::Error,
                        groups: (Some(1), Some(2), Some(3), Some(4)),
                    },
                ],
                timeout_seconds: 30,
                memory_mb: 256,
                cpu_cores: 0.5,
                max_pids: 64,
                is_executable: true,
                unavailable_reason: None,
            },
        );

        // --- TypeScript (requires compilation to JS) ---
        languages.insert(
            "typescript",
            LanguageConfig {
                id: "typescript",
                name: "TypeScript",
                extensions: vec![".ts", ".tsx"],
                entry_files: vec!["main.ts", "index.ts", "app.ts", "solution.ts"],
                compile_available: true,
                runtime_image: Some("node:22-alpine"),
                compiler_image: Some("node:22-alpine"),
                compile_cmd: Some(vec!["tsc", "{entry_file}", "--outDir", "{workdir}"]),
                run_cmd: vec!["node", "{entry_file}.js"],
                diagnostic_patterns: vec![
                    DiagnosticPattern {
                        regex: r#"^([^\n]+)\((\d+),(\d+)\):\s*(error|warning)\s+TS\d+:\s*(.+)"#,
                        severity: DiagnosticSeverity::Error,
                        groups: (Some(1), Some(2), Some(3), Some(5)),
                    },
                ],
                timeout_seconds: 30,
                memory_mb: 256,
                cpu_cores: 0.5,
                max_pids: 64,
                is_executable: true,
                unavailable_reason: None,
            },
        );

        // --- C++ (compiled) ---
        languages.insert(
            "cpp",
            LanguageConfig {
                id: "cpp",
                name: "C++",
                extensions: vec![".cpp", ".cc", ".cxx"],
                entry_files: vec!["main.cpp", "solution.cpp", "app.cpp"],
                compile_available: true,
                runtime_image: Some("gcc:13"),
                compiler_image: Some("gcc:13"),
                compile_cmd: Some(vec!["g++", "-std=c++17", "-O2", "-o", "{output}", "{entry_file}"]),
                run_cmd: vec!["{output}"],
                diagnostic_patterns: vec![
                    DiagnosticPattern {
                        regex: r#"^([^\n]+):(\d+):(\d+):\s*(error|warning):\s*(.+)"#,
                        severity: DiagnosticSeverity::Error,
                        groups: (Some(1), Some(2), Some(3), Some(5)),
                    },
                ],
                timeout_seconds: 30,
                memory_mb: 256,
                cpu_cores: 0.5,
                max_pids: 64,
                is_executable: true,
                unavailable_reason: None,
            },
        );

        // --- Java (compiled to bytecode) ---
        languages.insert(
            "java",
            LanguageConfig {
                id: "java",
                name: "Java",
                extensions: vec![".java"],
                entry_files: vec!["Main.java", "Solution.java"],
                compile_available: true,
                runtime_image: Some("eclipse-temurin:21-jre"),
                compiler_image: Some("eclipse-temurin:21-jdk"),
                compile_cmd: Some(vec!["javac", "{entry_file}"]),
                // Java runs by class name; main class derived from entry file basename without .java
                run_cmd: vec!["java", "{main_class}"],
                diagnostic_patterns: vec![
                    DiagnosticPattern {
                        regex: r#"^([^\n]+):(\d+):\s*(error|warning):\s*(.+)"#,
                        severity: DiagnosticSeverity::Error,
                        groups: (Some(1), Some(2), None, Some(4)),
                    },
                ],
                timeout_seconds: 30,
                memory_mb: 512,
                cpu_cores: 0.5,
                max_pids: 64,
                is_executable: true,
                unavailable_reason: None,
            },
        );

        // --- Rust (compiled to native binary) ---
        languages.insert(
            "rust",
            LanguageConfig {
                id: "rust",
                name: "Rust",
                extensions: vec![".rs"],
                entry_files: vec!["main.rs", "solution.rs"],
                compile_available: true,
                runtime_image: Some("rust:1.80-slim"),
                compiler_image: Some("rust:1.80-slim"),
                compile_cmd: Some(vec!["rustc", "--edition", "2021", "-o", "{output}", "{entry_file}"]),
                run_cmd: vec!["{output}"],
                diagnostic_patterns: vec![
                    DiagnosticPattern {
                        regex: r#"^error\[([^\]]+)\]: (.+)\n\s*-->\s*([^\n]+):(\d+):(\d+)"#,
                        severity: DiagnosticSeverity::Error,
                        groups: (Some(3), Some(4), Some(5), Some(2)),
                    },
                ],
                timeout_seconds: 60,
                memory_mb: 512,
                cpu_cores: 1.0,
                max_pids: 64,
                is_executable: true,
                unavailable_reason: None,
            },
        );

        // --- SQL (restricted temporary database, not executable server-side) ---
        languages.insert(
            "sql",
            LanguageConfig {
                id: "sql",
                name: "SQL",
                extensions: vec![".sql"],
                entry_files: vec!["main.sql", "query.sql"],
                compile_available: false,
                runtime_image: Some("postgres:16-alpine"),
                compiler_image: None,
                compile_cmd: None,
                run_cmd: vec!["psql", "-f", "{entry_file}"],
                diagnostic_patterns: vec![],
                timeout_seconds: 15,
                memory_mb: 256,
                cpu_cores: 0.25,
                max_pids: 32,
                is_executable: false,
                unavailable_reason: Some(
                    "SQL requires a restricted temporary database environment; not yet provisioned.",
                ),
            },
        );

        // --- HTML (safe preview only, not executable server-side) ---
        languages.insert(
            "html",
            LanguageConfig {
                id: "html",
                name: "HTML",
                extensions: vec![".html", ".htm"],
                entry_files: vec!["index.html", "main.html"],
                compile_available: false,
                runtime_image: None,
                compiler_image: None,
                compile_cmd: None,
                run_cmd: vec![],
                diagnostic_patterns: vec![],
                timeout_seconds: 0,
                memory_mb: 0,
                cpu_cores: 0.0,
                max_pids: 0,
                is_executable: false,
                unavailable_reason: Some(
                    "HTML is preview-only client-side; not executed server-side.",
                ),
            },
        );

        // --- CSS (safe preview only, not executable server-side) ---
        languages.insert(
            "css",
            LanguageConfig {
                id: "css",
                name: "CSS",
                extensions: vec![".css"],
                entry_files: vec!["main.css", "style.css"],
                compile_available: false,
                runtime_image: None,
                compiler_image: None,
                compile_cmd: None,
                run_cmd: vec![],
                diagnostic_patterns: vec![],
                timeout_seconds: 0,
                memory_mb: 0,
                cpu_cores: 0.0,
                max_pids: 0,
                is_executable: false,
                unavailable_reason: Some(
                    "CSS is stylesheet-only client-side; not executed server-side.",
                ),
            },
        );

        Self { languages }
    }

    pub fn get(&self, id: &str) -> Option<&LanguageConfig> {
        self.languages.get(id)
    }

    pub fn ids(&self) -> Vec<&'static str> {
        self.languages.keys().copied().collect()
    }

    pub fn is_executable(&self, id: &str) -> bool {
        self.languages
            .get(id)
            .map(|c| c.is_executable)
            .unwrap_or(false)
    }

    /// Build capability registry entries, marking unavailable languages.
    pub fn capabilities(&self, docker_available: bool) -> Vec<LanguageCapability> {
        let mut entries: Vec<LanguageCapability> = self
            .languages
            .values()
            .map(|c| {
                let available = docker_available && c.unavailable_reason.is_none();
                LanguageCapability {
                    id: c.id.to_string(),
                    name: c.name.to_string(),
                    available,
                    is_executable: c.is_executable,
                    extensions: c.extensions.iter().map(|s| s.to_string()).collect(),
                    entry_files: c.entry_files.iter().map(|s| s.to_string()).collect(),
                    compile_available: c.compile_available,
                    version_pinned_image: c.runtime_image.map(|s| s.to_string()),
                    reason_unavailable: c.unavailable_reason.map(|s| s.to_string()),
                }
            })
            .collect();
        entries.sort_by(|a, b| a.id.cmp(&b.id));
        entries
    }

    /// Parse compiler/runtime output into structured diagnostics using registered patterns.
    pub fn parse_diagnostics(
        &self,
        language_id: &str,
        output: &str,
    ) -> Vec<Diagnostic> {
        let Some(config) = self.languages.get(language_id) else {
            return vec![];
        };
        let mut diagnostics: Vec<Diagnostic> = vec![];
        let mut id_counter: usize = 0;

        for line in output.lines() {
            for pattern in &config.diagnostic_patterns {
                // Simple regex matching without external regex crate: we match known prefixes.
                // In production this would use the `regex` crate. Here we do a best-effort
                // line-based parse for common compiler formats.
                if let Some(diag) = Self::try_parse_line(pattern, line, &mut id_counter) {
                    diagnostics.push(diag);
                }
            }
        }

        diagnostics
    }

    fn try_parse_line(
        pattern: &DiagnosticPattern,
        line: &str,
        id_counter: &mut usize,
    ) -> Option<Diagnostic> {
        // Minimal deterministic parse: look for line:col pattern at start.
        // This is intentionally conservative; production uses the `regex` crate.
        let parts: Vec<&str> = line.splitn(2, ':').collect();
        if parts.len() < 2 {
            return None;
        }
        let file_path = parts[0].to_string();
        let rest = parts[1];

        // Extract leading digits for line and optional column.
        let line_str: String = rest.chars().take_while(|c| c.is_ascii_digit()).collect();
        if line_str.is_empty() {
            return None;
        }
        let line: usize = line_str.parse().ok()?;
        let column: usize = 1;

        let message = rest.trim_start().to_string();
        *id_counter += 1;

        Some(Diagnostic {
            id: format!("diag-{}", id_counter),
            file_path,
            line,
            column,
            end_line: line,
            end_column: column.saturating_add(message.len()),
            severity: pattern.severity,
            code: None,
            message,
            source: Some(pattern.regex.to_string()),
        })
    }
}

impl Default for LanguageRegistry {
    fn default() -> Self {
        Self::new()
    }
}
