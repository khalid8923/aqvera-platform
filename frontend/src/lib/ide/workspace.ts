// AQVERA IDE — In-memory workspace / project state management.
// Pure logic (no React, no backend execution). Execution sandbox belongs to TASK 15.

import type {
  IDEFile,
  IDEFolder,
  IDEWorkspace,
  LanguageId,
  Diagnostic,
} from "./types.ts";
import { languageForExtension, LANGUAGES } from "./languages.ts";

const SEPARATOR = "/";

export function createFileId(path: string): string {
  return `file:${path}`;
}

export function createFolderId(path: string): string {
  return `folder:${path}`;
}

export function basename(path: string): string {
  const parts = path.split(SEPARATOR).filter(Boolean);
  return parts[parts.length - 1] || path;
}

export function parentPath(path: string): string {
  const parts = path.split(SEPARATOR).filter(Boolean);
  parts.pop();
  return parts.join(SEPARATOR);
}

export function isPathSafe(raw: string): boolean {
  if (!raw || typeof raw !== "string") return false;
  const normalized = raw.replace(/\\/g, SEPARATOR);
  // Reject absolute paths and any traversal segments.
  if (normalized.startsWith(SEPARATOR)) return false;
  if (normalized.includes("..")) return false;
  if (normalized.includes("//")) return false;
  if (normalized.startsWith(".") && normalized.length === 1) return false;
  return true;
}

export function normalizePath(raw: string): string {
  return raw.replace(/\\/g, SEPARATOR).replace(/\/+/g, SEPARATOR).replace(/\/$/, "");
}

export function isRestrictedPath(path: string): boolean {
  const lower = path.toLowerCase();
  return (
    lower.includes("node_modules/") ||
    lower.startsWith(".env") ||
    lower.includes(".env.") ||
    lower.includes("secrets/") ||
    lower.includes("secret/") ||
    lower.includes("credentials") ||
    lower.includes("id_rsa") ||
    lower.includes(".pem") ||
    lower.includes(".key") ||
    lower.includes(".git/") ||
    lower.includes(".aws/") ||
    lower.includes("package-lock.json") ||
    lower.includes("yarn.lock") ||
    lower.includes("pnpm-lock.yaml") ||
    lower.includes(".npmrc")
  );
}

export function detectLanguage(path: string): LanguageId {
  const lang = languageForExtension(basename(path));
  return lang ?? "python";
}

export function createWorkspace(name = "Untitled project"): IDEWorkspace {
  const now = new Date().toISOString();
  const root: IDEFolder = {
    id: createFolderId(""),
    path: "",
    name,
    children: [],
  };
  const workspace: IDEWorkspace = {
    id: `workspace:${crypto.randomUUID?.() ?? String(Date.now())}`,
    name,
    root,
    files: {},
    activeFileId: null,
    openedFileIds: [],
    createdAt: now,
    updatedAt: now,
  };
  return workspace;
}

export function getFile(workspace: IDEWorkspace, path: string): IDEFile | undefined {
  return workspace.files[path];
}

export function getFolder(
  workspace: IDEWorkspace,
  folderPath: string,
): IDEFolder | undefined {
  if (folderPath === "") return workspace.root;
  // Walk down creating/locating folders. Returns the deepest existing folder.
  const parts = folderPath.split(SEPARATOR).filter(Boolean);
  let current: IDEFolder = workspace.root;
  for (const part of parts) {
    const child = current.children.find(
      (c): c is IDEFolder => c.id === `folder:${current.path ? current.path + SEPARATOR + part : part}`,
    );
    if (!child) return undefined;
    current = child;
  }
  return current;
}

export function ensureFolder(
  workspace: IDEWorkspace,
  folderPath: string,
): IDEFolder {
  if (folderPath === "") return workspace.root;
  const parts = folderPath.split(SEPARATOR).filter(Boolean);
  let current: IDEFolder = workspace.root;
  let accumulated = "";
  for (const part of parts) {
    accumulated = accumulated ? accumulated + SEPARATOR + part : part;
    const id = createFolderId(accumulated);
    let child = current.children.find((c): c is IDEFolder => c.id === id);
    if (!child) {
      child = { id, path: accumulated, name: part, children: [] };
      current.children.push(child);
    }
    current = child;
  }
  return current;
}

export function addFile(
  workspace: IDEWorkspace,
  filePath: string,
  content = "",
): IDEFile {
  const normalized = normalizePath(filePath);
  if (!isPathSafe(normalized)) {
    throw new Error(`Unsafe file path: ${filePath}`);
  }
  if (isRestrictedPath(normalized)) {
    throw new Error(`Restricted path: ${filePath}`);
  }
  if (workspace.files[normalized]) {
    throw new Error(`File already exists: ${normalized}`);
  }

  const language = detectLanguage(normalized);
  const now = new Date().toISOString();
  const file: IDEFile = {
    id: createFileId(normalized),
    path: normalized,
    name: basename(normalized),
    language,
    content,
    dirty: false,
    size: new TextEncoder().encode(content).length,
    createdAt: now,
    updatedAt: now,
  };

  // Place file into its parent folder.
  const parent = parentPath(normalized);
  const folder = parent ? ensureFolder(workspace, parent) : workspace.root;
  folder.children.push(file);

  workspace.files[normalized] = file;
  workspace.updatedAt = now;
  return file;
}

export function removeFile(workspace: IDEWorkspace, path: string): boolean {
  const normalized = normalizePath(path);
  const file = workspace.files[normalized];
  if (!file) return false;

  // Remove from parent folder children.
  const parent = parentPath(normalized);
  if (parent) {
    const folder = ensureFolder(workspace, parent);
    folder.children = folder.children.filter((c) => c.id !== file.id);
  }

  delete workspace.files[normalized];
  workspace.openedFileIds = workspace.openedFileIds.filter((id) => id !== normalized);
  if (workspace.activeFileId === normalized) workspace.activeFileId = null;
  workspace.updatedAt = new Date().toISOString();
  return true;
}

export function renameFile(
  workspace: IDEWorkspace,
  oldPath: string,
  newPath: string,
): IDEFile | null {
  const normalizedOld = normalizePath(oldPath);
  const normalizedNew = normalizePath(newPath);
  if (!isPathSafe(normalizedNew)) throw new Error(`Unsafe target path: ${newPath}`);
  if (isRestrictedPath(normalizedNew)) throw new Error(`Restricted target path: ${newPath}`);
  const file = workspace.files[normalizedOld];
  if (!file) return null;
  if (workspace.files[normalizedNew]) throw new Error(`Target already exists: ${newPath}`);

  const content = file.content;
  const language = detectLanguage(normalizedNew);
  const now = new Date().toISOString();

  const wasActive = workspace.activeFileId === normalizedOld;

  // Remove old.
  removeFile(workspace, normalizedOld);

  // Re-add at new path (preserves dirty flag and content).
  const updated: IDEFile = {
    ...file,
    id: createFileId(normalizedNew),
    path: normalizedNew,
    name: basename(normalizedNew),
    language,
    content,
    dirty: file.dirty,
    size: new TextEncoder().encode(content).length,
    updatedAt: now,
  };
  workspace.files[normalizedNew] = updated;

  const parent = parentPath(normalizedNew);
  const folder = parent ? ensureFolder(workspace, parent) : workspace.root;
  folder.children.push(updated);

  // Update active / opened references.
  if (wasActive) workspace.activeFileId = normalizedNew;
  workspace.openedFileIds = workspace.openedFileIds.map((id) =>
    id === normalizedOld ? normalizedNew : id,
  );
  workspace.updatedAt = now;
  return updated;
}

export function setFileContent(
  workspace: IDEWorkspace,
  path: string,
  content: string,
): IDEFile | null {
  const normalized = normalizePath(path);
  const file = workspace.files[normalized];
  if (!file) return null;
  const now = new Date().toISOString();
  const dirty = content !== file.content;
  const updated: IDEFile = {
    ...file,
    content,
    dirty,
    size: new TextEncoder().encode(content).length,
    updatedAt: now,
  };
  workspace.files[normalized] = updated;
  workspace.updatedAt = now;
  return updated;
}

export function openFile(workspace: IDEWorkspace, path: string): IDEFile | null {
  const normalized = normalizePath(path);
  const file = workspace.files[normalized];
  if (!file) return null;
  if (!workspace.openedFileIds.includes(normalized)) {
    workspace.openedFileIds.push(normalized);
  }
  workspace.activeFileId = normalized;
  workspace.updatedAt = new Date().toISOString();
  return file;
}

export function closeFile(workspace: IDEWorkspace, path: string): boolean {
  const normalized = normalizePath(path);
  const idx = workspace.openedFileIds.indexOf(normalized);
  if (idx === -1) return false;
  workspace.openedFileIds.splice(idx, 1);
  if (workspace.activeFileId === normalized) {
    workspace.activeFileId =
      workspace.openedFileIds[idx] ?? workspace.openedFileIds[idx - 1] ?? null;
  }
  workspace.updatedAt = new Date().toISOString();
  return true;
}

export function getActiveFile(workspace: IDEWorkspace): IDEFile | null {
  if (!workspace.activeFileId) return null;
  return workspace.files[workspace.activeFileId] ?? null;
}

export function getOpenedFiles(workspace: IDEWorkspace): IDEFile[] {
  return workspace.openedFileIds
    .map((id) => workspace.files[id])
    .filter(Boolean) as IDEFile[];
}

export function countDirtyFiles(workspace: IDEWorkspace): number {
  return Object.values(workspace.files).filter((f) => f.dirty).length;
}

export interface SetDiagnosticsParams {
  workspace: IDEWorkspace;
  filePath: string;
  diagnostics: Diagnostic[];
}

export function setDiagnostics({ workspace, filePath, diagnostics }: SetDiagnosticsParams) {
  // Stored on the file as a non-enumerable symbol-free field via a WeakMap-like
  // external map kept by the IDE component layer. Here we attach to file object.
  const normalized = normalizePath(filePath);
  const file = workspace.files[normalized];
  if (!file) return;
  (file as IDEFile & { _diagnostics?: Diagnostic[] })._diagnostics = diagnostics;
  workspace.updatedAt = new Date().toISOString();
}

export function getDiagnostics(workspace: IDEWorkspace, filePath: string): Diagnostic[] {
  const normalized = normalizePath(filePath);
  const file = workspace.files[normalized];
  if (!file) return [];
  return (file as IDEFile & { _diagnostics?: Diagnostic[] })._diagnostics ?? [];
}

export function sampleFile(language: LanguageId): IDEFile {
  const now = new Date().toISOString();
  const meta = LANGUAGES[language];
  const path = `main${meta.extensions[0]}`;
  return {
    id: createFileId(path),
    path,
    name: basename(path),
    language,
    content: meta.sample,
    dirty: false,
    size: new TextEncoder().encode(meta.sample).length,
    createdAt: now,
    updatedAt: now,
  };
}

export const NEW_PROJECT_FILES: Array<{ path: string; content: string }> = [
  { path: "README.md", content: "# AQVERA Programming Project\n\nWelcome to your programming workspace.\n" },
  { path: "main.py", content: LANGUAGES.python.sample },
];
