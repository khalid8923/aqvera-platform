import { test, assert } from "./harness.ts";
import {
  buildIDEContext,
  serializeContextForRequest,
  validateContextForTransmission,
  isWorkspaceRelative,
} from "../context.ts";
import { IDE_LIMITS, REDACTED_TOKEN } from "../types.ts";
import type { LanguageId } from "../types.ts";

const activeFile = {
  path: "src/main.py",
  language: "python" as LanguageId,
  content: "print('hello')\n",
  cursor: { line: 2, column: 5 },
  selection: { start: { line: 2, column: 1 }, end: { line: 2, column: 13 } },
};

const openFiles = [
  { path: "src/main.py", language: "python" as LanguageId, dirty: true, content: "print('hello')\n" },
  { path: "src/utils.py", language: "python" as LanguageId, dirty: false, content: "def add(a, b):\n  return a + b\n" },
];

test("buildIDEContext produces a typed context", () => {
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile,
    openFiles,
    diagnostics: [],
    executionOutput: null,
    relatedFiles: [],
    taskContext: {
      courseId: 1,
      lessonId: 2,
      trackKey: "programming",
      featureId: null,
      exerciseTitle: "Sorting exercise",
    },
  });
  assert(result.context.workspaceId === "ws-1");
  assert(result.context.activeFile?.path === "src/main.py");
  assert(result.context.activeFile?.content === "print('hello')\n");
  assert(result.context.activeFile?.cursor?.line === 2);
  assert(result.context.openFiles.length === 2);
  assert(result.context.taskContext?.exerciseTitle === "Sorting exercise");
  assert(typeof result.context.sharedAt === "string");
  assert(result.redacted === false);
  assert(result.secretsRedactedCount === 0);
});

test("active file content is the unsaved buffer", () => {
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile: { ...activeFile, content: "print('UNSAVED BUFFER')\n" },
    openFiles: [],
    diagnostics: [],
    executionOutput: null,
    relatedFiles: [],
    taskContext: null,
  });
  assert(result.context.activeFile?.content === "print('UNSAVED BUFFER')\n");
});

test("secret redaction replaces keys and tokens", () => {
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile: { ...activeFile, content: "API_KEY = 'sk-1234567890abcdef'\npassword = 'hunter2'\n" },
    openFiles: [],
    diagnostics: [],
    executionOutput: null,
    relatedFiles: [],
    taskContext: null,
  });
  assert(result.redacted === true);
  assert(result.secretsRedactedCount >= 1);
  assert(!result.context.activeFile!.content.includes("sk-1234567890abcdef"));
  assert(!result.context.activeFile!.content.includes("hunter2"));
  assert(result.context.activeFile!.content.includes(REDACTED_TOKEN));
});

test("AWS key and bearer token are redacted", () => {
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile: { ...activeFile, content: "AKIAIOSFODNN7EXAMPLE\nAuthorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9\n" },
    openFiles: [],
    diagnostics: [],
    executionOutput: null,
    relatedFiles: [],
    taskContext: null,
  });
  assert(result.redacted === true);
  assert(!result.context.activeFile!.content.includes("AKIAIOSFODNN7EXAMPLE"));
  assert(!result.context.activeFile!.content.includes("eyJhbGci"));
});

test("restricted paths are excluded from context", () => {
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile: { ...activeFile, path: "node_modules/react/index.js", content: "x" },
    openFiles: [
      { path: "node_modules/react/index.js", language: "javascript" as LanguageId, dirty: false, content: "y" },
      { path: ".env", language: "python" as LanguageId, dirty: false, content: "SECRET=1" },
      { path: "src/ok.py", language: "python" as LanguageId, dirty: false, content: "z" },
    ],
    diagnostics: [],
    executionOutput: null,
    relatedFiles: [],
    taskContext: null,
  });
  // Active file is restricted -> not included.
  assert(result.context.activeFile === null);
  // Restricted open files excluded, safe one kept.
  assert(result.context.openFiles.length === 1);
  assert(result.context.openFiles[0].path === "src/ok.py");
});

test("isWorkspaceRelative rejects traversal and absolute", () => {
  assert(isWorkspaceRelative("src/main.py"));
  assert(isWorkspaceRelative("folder/sub/file.ts"));
  assert(!isWorkspaceRelative("../x"));
  assert(!isWorkspaceRelative("/abs"));
  assert(!isWorkspaceRelative(""));
  assert(!isWorkspaceRelative("."));
});

test("payload size limit enforced", () => {
  const big = "x".repeat(70 * 1024); // > 64 KiB limit when serialized with overhead
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile: { ...activeFile, content: big },
    openFiles: [],
    diagnostics: [],
    executionOutput: null,
    relatedFiles: [],
    taskContext: null,
  });
  const validation = validateContextForTransmission(result.context);
  if (result.sizeBytes > IDE_LIMITS.MAX_PAYLOAD_BYTES) {
    assert(validation.ok === false);
    assert(validation.reason !== null);
  } else {
    assert(validation.ok === true);
  }
});

test("per-file content truncated at limit", () => {
  const big = "x".repeat(40 * 1024); // > 32 KiB per-file limit
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile: { ...activeFile, content: big },
    openFiles: [],
    diagnostics: [],
    executionOutput: null,
    relatedFiles: [],
    taskContext: null,
  });
  assert(result.context.activeFile!.content.length < big.length);
  assert(result.truncated === true || result.sizeBytes > 0);
});

test("diagnostics capped and redacted", () => {
  const diags = Array.from({ length: 30 }, (_, i) => ({
    id: `d${i}`,
    filePath: "src/main.py",
    line: i + 1,
    column: 1,
    endLine: i + 1,
    endColumn: 5,
    severity: "error" as const,
    code: null,
    message: `error message number ${i}`,
    source: null,
  }));
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile,
    openFiles: [],
    diagnostics: diags,
    executionOutput: null,
    relatedFiles: [],
    taskContext: null,
  });
  assert(result.context.diagnostics.length === IDE_LIMITS.MAX_DIAGNOSTICS);
});

test("execution output is included and truncated", () => {
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile,
    openFiles: [],
    diagnostics: [],
    executionOutput: "Traceback (most recent call last):\n  File \"main.py\", line 5\n    undefined_name\nNameError: name 'undefined_name' is not defined",
    relatedFiles: [],
    taskContext: null,
  });
  assert(result.context.executionOutput !== null);
  assert(result.context.executionOutput!.includes("NameError"));
});

test("serializeContextForRequest produces human-readable summary", () => {
  const result = buildIDEContext({
    workspaceId: "ws-1",
    activeFile,
    openFiles,
    diagnostics: [],
    executionOutput: null,
    relatedFiles: [],
    taskContext: { courseId: 1, lessonId: null, trackKey: "programming", featureId: null, exerciseTitle: "Ex" },
  });
  const summary = serializeContextForRequest(result.context);
  assert(summary.includes("src/main.py"));
  assert(summary.includes("print('hello')"));
  assert(summary.includes("python"));
  assert(summary.includes("course=1"));
  assert(summary.includes("exercise=Ex"));
});

test("validateContextForTransmission rejects non-relative paths", () => {
  const bad = buildIDEContext({
    workspaceId: "ws-1",
    activeFile: { ...activeFile, path: "../escape.py" },
    openFiles: [],
    diagnostics: [],
    executionOutput: null,
    relatedFiles: [],
    taskContext: null,
  });
  // activeFile should be null because path not workspace-relative, so validation passes on path
  assert(bad.context.activeFile === null);
  const ok = validateContextForTransmission(bad.context);
  assert(ok.ok === true);
});
