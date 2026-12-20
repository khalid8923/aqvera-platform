import { test, assert, assertEquals, assertThrows } from "./harness.ts";
import {
  createWorkspace,
  addFile,
  removeFile,
  renameFile,
  setFileContent,
  openFile,
  closeFile,
  getActiveFile,
  getOpenedFiles,
  countDirtyFiles,
  isPathSafe,
  isRestrictedPath,
  normalizePath,
  detectLanguage,
  sampleFile,
} from "../workspace.ts";

test("createWorkspace initializes empty workspace", () => {
  const ws = createWorkspace("proj");
  assertEquals(ws.name, "proj");
  assertEquals(ws.activeFileId, null);
  assertEquals(ws.files, {});
  assertEquals(ws.openedFileIds, []);
});

test("addFile creates a file and detects language", () => {
  const ws = createWorkspace("proj");
  const file = addFile(ws, "src/main.py", "print(1)\n");
  assertEquals(file.path, "src/main.py");
  assertEquals(file.language, "python");
  assertEquals(file.dirty, false);
  assertEquals(ws.files["src/main.py"], file);
  assertEquals(countDirtyFiles(ws), 0);
});

test("addFile rejects unsafe and restricted paths", () => {
  const ws = createWorkspace("proj");
  assertThrows(() => addFile(ws, "../secret.py"), "path traversal rejected");
  assertThrows(() => addFile(ws, "/etc/passwd"), "absolute path rejected");
  assertThrows(() => addFile(ws, "node_modules/x.js"), "node_modules restricted");
  assertThrows(() => addFile(ws, ".env"), "env restricted");
  assertThrows(() => addFile(ws, "config/secret.key"), "key restricted");
  const ws2 = createWorkspace("proj");
  addFile(ws2, "src/main.py", "x");
  assertThrows(() => addFile(ws2, "src/main.py", "y"), "duplicate rejected");
});

test("restricted path detection", () => {
  assert(isRestrictedPath("node_modules/react/index.js"));
  assert(isRestrictedPath(".env"));
  assert(isRestrictedPath("secrets/key.txt"));
  assert(!isRestrictedPath("src/main.py"));
  assert(!isRestrictedPath("README.md"));
});

test("isPathSafe rejects traversal and absolute", () => {
  assert(isPathSafe("src/main.py"));
  assert(isPathSafe("folder/sub/file.ts"));
  assert(!isPathSafe("../x"));
  assert(!isPathSafe("/abs"));
  assert(!isPathSafe("a//b"));
});

test("normalizePath collapses separators", () => {
  assertEquals(normalizePath("src//main.py"), "src/main.py");
  assertEquals(normalizePath("src/./main.py"), "src/./main.py"); // not dot-segment aware, just slash collapse
});

test("setFileContent marks dirty", () => {
  const ws = createWorkspace("proj");
  addFile(ws, "main.py", "print(1)\n");
  const updated = setFileContent(ws, "main.py", "print(2)\n");
  assert(updated !== null);
  assert(updated!.dirty);
  assertEquals(updated!.content, "print(2)\n");
  assertEquals(countDirtyFiles(ws), 1);
});

test("openFile tracks active and opened files", () => {
  const ws = createWorkspace("proj");
  addFile(ws, "a.py", "a");
  addFile(ws, "b.py", "b");
  openFile(ws, "a.py");
  assertEquals(getActiveFile(ws)?.path, "a.py");
  assertEquals(getOpenedFiles(ws).map((f) => f.path), ["a.py"]);
  openFile(ws, "b.py");
  assertEquals(getActiveFile(ws)?.path, "b.py");
  assertEquals(getOpenedFiles(ws).map((f) => f.path), ["a.py", "b.py"]);
});

test("closeFile removes from opened and switches active", () => {
  const ws = createWorkspace("proj");
  addFile(ws, "a.py", "a");
  addFile(ws, "b.py", "b");
  openFile(ws, "a.py");
  openFile(ws, "b.py");
  closeFile(ws, "a.py");
  assert(getOpenedFiles(ws).every((f) => f.path !== "a.py"));
  assertEquals(getActiveFile(ws)?.path, "b.py");
  closeFile(ws, "b.py");
  assertEquals(getActiveFile(ws), null);
  assertEquals(getOpenedFiles(ws).length, 0);
});

test("renameFile moves file and updates references", () => {
  const ws = createWorkspace("proj");
  addFile(ws, "old.py", "print(1)");
  openFile(ws, "old.py");
  const renamed = renameFile(ws, "old.py", "new.py");
  assert(renamed !== null);
  assertEquals(renamed!.path, "new.py");
  assert(ws.files["old.py"] === undefined);
  assert(ws.files["new.py"] !== undefined);
  assertEquals(getActiveFile(ws)?.path, "new.py");
});

test("removeFile deletes and clears active if needed", () => {
  const ws = createWorkspace("proj");
  addFile(ws, "a.py", "a");
  openFile(ws, "a.py");
  removeFile(ws, "a.py");
  assert(ws.files["a.py"] === undefined);
  assertEquals(getActiveFile(ws), null);
});

test("sampleFile returns starter content per language", () => {
  for (const lang of ["python", "javascript", "typescript", "cpp", "java", "rust", "sql", "html", "css"] as const) {
    const f = sampleFile(lang);
    assert(f.language === lang);
    assert(f.content.length > 0);
    assert(f.dirty === false);
  }
});

test("detectLanguage maps extensions", () => {
  assertEquals(detectLanguage("src/main.py"), "python");
  assertEquals(detectLanguage("app.ts"), "typescript");
  assertEquals(detectLanguage("style.css"), "css");
  assertEquals(detectLanguage("page.html"), "html");
  assertEquals(detectLanguage("query.sql"), "sql");
  assertEquals(detectLanguage("unknown.xyz"), "python");
});
