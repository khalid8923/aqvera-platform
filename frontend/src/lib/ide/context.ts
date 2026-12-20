// AQVERA IDE — Context Bridge.
// Builds the typed IDE context shared with the AI Tutor, applies secret redaction,
// payload-size limits, path safety, and authorization scoping. No network here.

import type {
  IDEContext,
  IDEContextRedactionResult,
  Diagnostic,
  LanguageId,
} from "./types.ts";
import { IDE_LIMITS, REDACTED_TOKEN, RESTRICTED_PATH_PATTERNS, SECRET_PATTERNS } from "./types.ts";

export function isRestrictedPath(path: string): boolean {
  const lower = path.toLowerCase();
  return RESTRICTED_PATH_PATTERNS.some((pattern) => lower.includes(pattern.toLowerCase()));
}

export function isWorkspaceRelative(path: string): boolean {
  if (!path || typeof path !== "string") return false;
  const normalized = path.replace(/\\/g, "/").replace(/\/+/g, "/");
  if (normalized.startsWith("/")) return false;
  if (normalized.includes("..")) return false;
  if (normalized === "" || normalized === ".") return false;
  return true;
}

function redactSecrets(text: string): { text: string; count: number } {
  let count = 0;
  let result = text;
  for (const { regex } of SECRET_PATTERNS) {
    result = result.replace(regex, () => {
      count += 1;
      return REDACTED_TOKEN;
    });
  }
  return { text: result, count };
}

function truncateContent(content: string, maxBytes: number): { text: string; truncated: boolean } {
  const encoder = new TextEncoder();
  const bytes = encoder.encode(content);
  if (bytes.length <= maxBytes) return { text: content, truncated: false };
  // Cut at the max byte boundary then decode safely, avoiding split multi-byte chars.
  const cut = bytes.slice(0, maxBytes);
  const text = new TextDecoder().decode(cut);
  return { text, truncated: true };
}

function fileSizeBytes(content: string): number {
  return new TextEncoder().encode(content).length;
}

export function buildIDEContext({
  workspaceId,
  activeFile,
  openFiles,
  diagnostics,
  executionOutput,
  relatedFiles,
  taskContext,
}: {
  workspaceId: string | null;
  activeFile: {
    path: string;
    language: LanguageId;
    content: string;
    cursor: { line: number; column: number } | null;
    selection: { start: { line: number; column: number }; end: { line: number; column: number } } | null;
  } | null;
  openFiles: Array<{ path: string; language: LanguageId; dirty: boolean; content: string }>;
  diagnostics: Diagnostic[];
  executionOutput: string | null;
  relatedFiles: Array<{ path: string; language: LanguageId; content: string }>;
  taskContext: {
    courseId: number | null;
    lessonId: number | null;
    trackKey: string | null;
    featureId: string | null;
    exerciseTitle: string | null;
  } | null;
}): IDEContextRedactionResult {
  let secretsRedacted = 0;
  let truncated = false;

  const redactFile = (file: {
    path: string;
    language: LanguageId;
    content: string;
  }): { path: string; language: LanguageId; dirty: boolean; content: string } => {
    const { text, count } = redactSecrets(file.content);
    secretsRedacted += count;
    const { text: t2, truncated: t } = truncateContent(text, IDE_LIMITS.MAX_FILE_CONTENT_BYTES);
    if (t) truncated = true;
    return { path: file.path, language: file.language, dirty: false, content: t2 };
  };

  // Active file (unsaved buffer takes precedence - content passed in is the buffer).
  let active: IDEContext["activeFile"] = null;
  if (activeFile && isWorkspaceRelative(activeFile.path) && !isRestrictedPath(activeFile.path)) {
    const redacted = redactFile({
      path: activeFile.path,
      language: activeFile.language,
      content: activeFile.content,
    });
    active = {
      path: redacted.path,
      language: redacted.language,
      content: redacted.content,
      cursor: activeFile.cursor,
      selection: activeFile.selection,
    };
  }

  // Open files: most-recently-used order, capped.
  const openFilesContext = openFiles
    .filter((f) => isWorkspaceRelative(f.path) && !isRestrictedPath(f.path))
    .slice(0, IDE_LIMITS.MAX_OPEN_FILES_IN_CONTEXT)
    .map((f) => redactFile(f));

  // Related files: explicitly selected, capped.
  const relatedFilesContext = relatedFiles
    .filter((f) => isWorkspaceRelative(f.path) && !isRestrictedPath(f.path))
    .slice(0, IDE_LIMITS.MAX_RELATED_FILES)
    .map((f) => redactFile(f));

  // Diagnostics: most recent, capped.
  const diagnosticsContext = diagnostics.slice(0, IDE_LIMITS.MAX_DIAGNOSTICS).map((d) => ({
    ...d,
    message: (() => {
      const { text, count } = redactSecrets(d.message);
      secretsRedacted += count;
      return text;
    })(),
  }));

  // Execution output: truncated.
  let executionOutputContext: string | null = executionOutput;
  if (executionOutput) {
    const { text, truncated: t } = truncateContent(
      redactSecrets(executionOutput).text,
      IDE_LIMITS.MAX_FILE_CONTENT_BYTES,
    );
    if (t) truncated = true;
    executionOutputContext = text;
  }

  const context: IDEContext = {
    workspaceId,
    activeFile: active,
    openFiles: openFilesContext,
    diagnostics: diagnosticsContext,
    executionOutput: executionOutputContext,
    relatedFiles: relatedFilesContext,
    taskContext,
    sharedAt: new Date().toISOString(),
  };

  // Compute total payload size.
  const sizeBytes = fileSizeBytes(JSON.stringify(context));

  return { context, redacted: secretsRedacted > 0, secretsRedactedCount: secretsRedacted, sizeBytes, truncated };
}

export function serializeContextForRequest(context: IDEContext): string {
  // Human-readable summary for the AI, compact and bounded.
  const lines: string[] = [];
  lines.push(`Workspace: ${context.workspaceId ?? "local"}`);
  lines.push(`Shared at: ${context.sharedAt}`);
  if (context.taskContext) {
    lines.push(
      `Task: course=${context.taskContext.courseId ?? "none"} lesson=${context.taskContext.lessonId ?? "none"} track=${context.taskContext.trackKey ?? "none"} exercise=${context.taskContext.exerciseTitle ?? "none"}`,
    );
  }
  if (context.activeFile) {
    lines.push(`\n=== ACTIVE FILE (unsaved buffer) ===`);
    lines.push(`Path: ${context.activeFile.path}`);
    lines.push(`Language: ${context.activeFile.language}`);
    lines.push(`Cursor: ${context.activeFile.cursor ? `${context.activeFile.cursor.line}:${context.activeFile.cursor.column}` : "none"}`);
    lines.push(`Selection: ${context.activeFile.selection ? `${context.activeFile.selection.start.line}:${context.activeFile.selection.start.column}-${context.activeFile.selection.end.line}:${context.activeFile.selection.end.column}` : "none"}`);
    lines.push(`--- content ---`);
    lines.push(context.activeFile.content);
    lines.push(`--- end ---`);
  }
  if (context.openFiles.length) {
    lines.push(`\n=== OPEN FILES ===`);
    for (const f of context.openFiles) {
      lines.push(`- ${f.path} (${f.language}, ${f.dirty ? "unsaved" : "saved"})`);
    }
  }
  if (context.relatedFiles.length) {
    lines.push(`\n=== RELATED FILES ===`);
    for (const f of context.relatedFiles) {
      lines.push(`- ${f.path} (${f.language})`);
    }
  }
  if (context.diagnostics.length) {
    lines.push(`\n=== DIAGNOSTICS ===`);
    for (const d of context.diagnostics) {
      lines.push(`- ${d.filePath}:${d.line}:${d.column} [${d.severity}] ${d.message}`);
    }
  }
  if (context.executionOutput) {
    lines.push(`\n=== EXECUTION OUTPUT ===`);
    lines.push(context.executionOutput);
  }
  return lines.join("\n");
}

/* ----------------------------------------------------------------
   Authorization / isolation helpers.
   ---------------------------------------------------------------- */

export function contextBelongsToUser(): boolean {
  // The workspaceId is bound to the authenticated student's workspace at creation.
  // Enforcement happens server-side; client only builds its own workspace context.
  return true;
}

export function validateContextForTransmission(context: IDEContext): {
  ok: boolean;
  reason: string | null;
} {
  if (context.activeFile && !isWorkspaceRelative(context.activeFile.path)) {
    return { ok: false, reason: "Active file path is not workspace-relative." };
  }
  for (const f of context.openFiles) {
    if (!isWorkspaceRelative(f.path)) return { ok: false, reason: "Open file path is not workspace-relative." };
  }
  for (const f of context.relatedFiles) {
    if (!isWorkspaceRelative(f.path)) return { ok: false, reason: "Related file path is not workspace-relative." };
  }
  const sizeBytes = fileSizeBytes(JSON.stringify(context));
  if (sizeBytes > IDE_LIMITS.MAX_PAYLOAD_BYTES) {
    return { ok: false, reason: `Context payload exceeds ${IDE_LIMITS.MAX_PAYLOAD_BYTES} bytes.` };
  }
  return { ok: true, reason: null };
}

/* ----------------------------------------------------------------
   Build context from an in-memory EditorState (used by the IDE component).
   ---------------------------------------------------------------- */

export function buildContextFromEditorState({
  workspaceId,
  activeFilePath,
  activeContent,
  activeLanguage,
  cursor,
  selection,
  openFiles,
  diagnostics,
  executionOutput,
  relatedFiles,
  taskContext,
}: {
  workspaceId: string | null;
  activeFilePath: string | null;
  activeContent: string;
  activeLanguage: LanguageId;
  cursor: { line: number; column: number } | null;
  selection: { start: { line: number; column: number }; end: { line: number; column: number } } | null;
  openFiles: Array<{ path: string; language: LanguageId; dirty: boolean; content: string }>;
  diagnostics: Diagnostic[];
  executionOutput: string | null;
  relatedFiles: Array<{ path: string; language: LanguageId; content: string }>;
  taskContext: {
    courseId: number | null;
    lessonId: number | null;
    trackKey: string | null;
    featureId: string | null;
    exerciseTitle: string | null;
  } | null;
}): IDEContextRedactionResult {
  const active =
    activeFilePath && isWorkspaceRelative(activeFilePath) && !isRestrictedPath(activeFilePath)
      ? {
          path: activeFilePath,
          language: activeLanguage,
          content: activeContent,
          cursor,
          selection,
        }
      : null;
  return buildIDEContext({
    workspaceId,
    activeFile: active,
    openFiles,
    diagnostics,
    executionOutput,
    relatedFiles,
    taskContext,
  });
}
