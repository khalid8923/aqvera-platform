// AQVERA IDE — Typed contracts for the in-browser Programming workspace.
// Pure TypeScript (no React) so the contracts and context bridge are independently testable.

export type LanguageId =
  | "python"
  | "javascript"
  | "typescript"
  | "cpp"
  | "java"
  | "rust"
  | "sql"
  | "html"
  | "css";

export interface LanguageMeta {
  id: LanguageId;
  label: string;
  extensions: string[];
  aceMode: string; // conceptual editor mode identifier
  sample: string;  // default starter code for new files
}

export interface IDEFile {
  id: string;
  path: string; // workspace-relative, e.g. "src/main.py"
  name: string;
  language: LanguageId;
  content: string;
  dirty: boolean;
  size: number;
  createdAt: string;
  updatedAt: string;
}

export interface IDEFolder {
  id: string;
  path: string;
  name: string;
  children: Array<IDEFile | IDEFolder>;
}

export interface IDEWorkspace {
  id: string;
  name: string;
  root: IDEFolder;
  files: Record<string, IDEFile>;
  activeFileId: string | null;
  openedFileIds: string[]; // tab order
  createdAt: string;
  updatedAt: string;
}

export type EditorTheme = "aquvera-dark" | "aquvera-light";

export interface EditorSettings {
  theme: EditorTheme;
  fontSize: number;
  tabSize: number;
  insertSpaces: boolean;
  wordWrap: boolean;
  lineNumbers: boolean;
}

export interface Diagnostic {
  id: string;
  filePath: string;
  line: number; // 1-based
  column: number; // 1-based
  endLine: number;
  endColumn: number;
  severity: "error" | "warning" | "info" | "hint";
  code: string | null;
  message: string;
  source: string | null;
}

export interface CursorPosition {
  line: number; // 1-based
  column: number; // 1-based
}

export interface SelectionRange {
  start: CursorPosition;
  end: CursorPosition;
}

export interface EditorState {
  value: string;
  language: LanguageId;
  cursor: CursorPosition;
  selection: SelectionRange | null;
  scrollTop: number;
}

/* ----------------------------------------------------------------
   IDE Context Bridge — what may be shared with the AI Tutor.
   ---------------------------------------------------------------- */

export interface IDEContextFile {
  path: string; // workspace-relative only
  language: LanguageId;
  dirty: boolean;
  content: string; // current unsaved buffer
}

export interface IDEContext {
  workspaceId: string | null;
  activeFile: {
    path: string; // workspace-relative only
    language: LanguageId;
    content: string; // current unsaved buffer
    cursor: CursorPosition | null;
    selection: SelectionRange | null;
  } | null;
  openFiles: IDEContextFile[];
  diagnostics: Diagnostic[];
  executionOutput: string | null;
  relatedFiles: IDEContextFile[];
  taskContext: {
    courseId: number | null;
    lessonId: number | null;
    trackKey: string | null;
    featureId: string | null;
    exerciseTitle: string | null;
  } | null;
  sharedAt: string; // ISO-8601
}

export interface IDEContextRedactionResult {
  context: IDEContext;
  redacted: boolean;
  secretsRedactedCount: number;
  sizeBytes: number;
  truncated: boolean;
}

export interface IDEContextRequest {
  question: string;
  ideContext: IDEContext;
}

/* ----------------------------------------------------------------
   Limits (hard caps for the AI context payload).
   ---------------------------------------------------------------- */

export const IDE_LIMITS = {
  MAX_PAYLOAD_BYTES: 64 * 1024,          // 64 KiB total context sent to the AI
  MAX_FILE_CONTENT_BYTES: 32 * 1024,     // 32 KiB per file content
  MAX_OPEN_FILES_IN_CONTEXT: 5,          // most-recently-used open files
  MAX_RELATED_FILES: 3,                  // explicitly related files
  MAX_DIAGNOSTICS: 20,                   // most recent diagnostics
} as const;

/* ----------------------------------------------------------------
   Restricted paths that must never leave the workspace or be indexed.
   ---------------------------------------------------------------- */

export const RESTRICTED_PATH_PATTERNS = [
  "node_modules/",
  ".env",
  ".env.",
  "secrets",
  "secret",
  "credentials",
  "id_rsa",
  ".pem",
  ".key",
  ".git/",
  ".aws/",
  "npmrc",
  ".npmrc",
  "yarn.lock",
  "package-lock.json",
  "pnpm-lock.yaml",
] as const;

export const SECRET_PATTERNS: Array<{ name: string; regex: RegExp }> = [
  { name: "api_key", regex: /(?:api[_-]?key|apikey)\s*[:=]\s*["']?[A-Za-z0-9_.-]{8,}/i },
  { name: "secret_key", regex: /(?:secret[_-]?key|secretkey)\s*[:=]\s*["']?[A-Za-z0-9_.-]{8,}/i },
  { name: "access_token", regex: /(?:access[_-]?token|accesstoken)\s*[:=]\s*["']?[A-Za-z0-9_.-]{8,}/i },
  { name: "aws_key", regex: /AKIA[0-9A-Z]{16}/ },
  { name: "private_key", regex: /-----BEGIN\s+(?:RSA\s+)?PRIVATE KEY-----/ },
  { name: "password", regex: /(?:passwd|password|pwd)\s*[:=]\s*["']?[^\s"']{6,}/i },
  { name: "github_token", regex: /ghp_[A-Za-z0-9]{36,}/ },
  { name: "bearer_token", regex: /Bearer\s+[A-Za-z0-9\-_=.]{16,}/i },
] as const;

export const REDACTED_TOKEN = "[REDACTED]";
