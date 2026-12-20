// AQVERA IDE library public API.

export type {
  LanguageId,
  LanguageMeta,
  IDEFile,
  IDEFolder,
  IDEWorkspace,
  EditorTheme,
  EditorSettings,
  Diagnostic,
  CursorPosition,
  SelectionRange,
  EditorState,
  IDEContext,
  IDEContextFile,
  IDEContextRedactionResult,
  IDEContextRequest,
} from "./types.ts";

export { IDE_LIMITS, RESTRICTED_PATH_PATTERNS, SECRET_PATTERNS, REDACTED_TOKEN } from "./types.ts";

export {
  createWorkspace,
  getFile,
  getFolder,
  ensureFolder,
  addFile,
  removeFile,
  renameFile,
  setFileContent,
  openFile,
  closeFile,
  getActiveFile,
  getOpenedFiles,
  countDirtyFiles,
  setDiagnostics,
  getDiagnostics,
  sampleFile,
  NEW_PROJECT_FILES,
  createFileId,
  createFolderId,
  basename,
  parentPath,
  isPathSafe,
  normalizePath,
  isRestrictedPath,
  detectLanguage,
} from "./workspace.ts";

export {
  LANGUAGES,
  languageForExtension,
  languageForId,
  highlightLine,
  highlightCode,
  DEFAULT_SETTINGS,
} from "./languages.ts";

export {
  buildIDEContext,
  serializeContextForRequest,
  buildContextFromEditorState,
  isRestrictedPath as contextIsRestrictedPath,
  isWorkspaceRelative,
  validateContextForTransmission,
  contextBelongsToUser,
} from "./context.ts";
