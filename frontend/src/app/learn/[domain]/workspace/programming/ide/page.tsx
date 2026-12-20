"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { CompassIcon, SparkIcon, EyeIcon } from "@/components/Icons";
import { FileExplorer } from "./FileExplorer";
import { EditorTabs } from "./EditorTabs";
import { CodeEditor } from "./CodeEditor";
import { IDEStatusBar } from "./IDEStatusBar";
import { IDEContextPanel } from "./IDEContextPanel";
import {
  createWorkspace,
  addFile,
  closeFile,
  getActiveFile,
  getOpenedFiles,
  NEW_PROJECT_FILES,
  openFile,
  setFileContent,
  IDE_LIMITS,
  buildContextFromEditorState,
  serializeContextForRequest,
  detectLanguage,
  type LanguageId,
} from "@/lib/ide";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { ChatMessage } from "@/lib/api";

interface SimulationLaunch {
  key: string;
  label: string;
}

const SIMULATION_LAUNCHES: SimulationLaunch[] = [
  { key: "sim-bubble-sort", label: "Bubble sort visualization" },
  { key: "sim-binary-search", label: "Binary search visualization" },
  { key: "sim-bfs", label: "BFS graph traversal" },
  { key: "sim-dijkstra", label: "Dijkstra shortest path" },
];

interface IDEWorkspaceProps {
  courseId?: number | null;
  lessonId?: number | null;
  trackKey?: string | null;
  featureId?: string | null;
  exerciseTitle?: string | null;
}

function seedWorkspace() {
  const next = createWorkspace("AQVERA Programming Project");
  for (const f of NEW_PROJECT_FILES) {
    addFile(next, f.path, f.content);
  }
  return next;
}

export function ProgrammingIDEWorkspace({
  courseId,
  lessonId,
  trackKey,
  featureId,
  exerciseTitle,
}: IDEWorkspaceProps) {
  const { isAuthenticated } = useAuth();
  const api = useAdaptiveLearningApi();

  const defaultPath = NEW_PROJECT_FILES[0].path;
  const defaultContent = NEW_PROJECT_FILES[0].content;
  const defaultLanguage = detectLanguage(defaultPath);

  // The workspace is the single source of truth for files, the active file,
  // and the opened-file (tab) list. editorValue/buffers hold the live editing
  // buffers (including unsaved changes) keyed by path.
  const [workspace, setWorkspace] = useState(() => seedWorkspace());
  const [editorValue, setEditorValue] = useState(defaultContent);
  const [buffers, setBuffers] = useState<Record<string, string>>({ [defaultPath]: defaultContent });
  const [language, setLanguage] = useState<LanguageId>(defaultLanguage);
  const [cursor, setCursor] = useState<{ line: number; column: number } | null>({ line: 1, column: 1 });
  const [selection, setSelection] = useState<{ start: { line: number; column: number }; end: { line: number; column: number } } | null>(null);
  const [diagnostics, setDiagnostics] = useState<Array<{ line: number; column: number; message: string; severity: "error" | "warning" | "info" }>>([]);
  const [executionOutput, setExecutionOutput] = useState<string | null>(null);
  const [aiSending, setAiSending] = useState(false);
  const [aiError, setAiError] = useState("");
  const [aiStatus, setAiStatus] = useState<{ configured: boolean; message: string } | null>(null);
  const [showContextPanel, setShowContextPanel] = useState(false);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [aiInput, setAiInput] = useState("");

  /* ---- Execution (TASK 15) state ---- */
  const [executionCapabilities, setExecutionCapabilities] = useState<
    | {
        languages: Array<{
          id: string;
          name: string;
          available: boolean;
          extensions: string[];
          entry_files: string[];
          compile_available: boolean;
          version_pinned_image: string | null;
          reason_unavailable: string | null;
        }>;
        sandbox_backend: string;
        sandbox_hardened: boolean;
        limitations: string[];
      }
    | null
  >(null);
  const [capabilitiesError, setCapabilitiesError] = useState<string | null>(null);
  const [currentExecutionId, setCurrentExecutionId] = useState<string | null>(null);
  const [executionStatus, setExecutionStatus] = useState<string | null>(null);
  const [executionStdout, setExecutionStdout] = useState<string | null>(null);
  const [executionStderr, setExecutionStderr] = useState<string | null>(null);
  const [executionExitCode, setExecutionExitCode] = useState<number | null>(null);
  const [executionDiagnostics, setExecutionDiagnostics] = useState<Array<{
    id: string;
    filePath: string;
    line: number;
    column: number;
    endLine: number;
    endColumn: number;
    severity: string;
    code: string | null;
    message: string;
    source: string | null;
  }>>([]);
  const [isPolling, setIsPolling] = useState(false);

  const activeFile = useMemo(() => getActiveFile(workspace), [workspace]);
  const openedFiles = useMemo(() => getOpenedFiles(workspace), [workspace]);
  const activePath = workspace.activeFileId;

  useEffect(() => {
    void (async () => {
      try {
        const status = await api.getAiStatus();
        setAiStatus({ configured: !!status.configured, message: status.message });
    } catch {
      setAiStatus({ configured: false, message: "AI provider status unavailable." });
    }
    })
  }, [api]);

  /* Load execution capabilities on mount. Languages without a verified
     runtime must not show a Run button. */
  useEffect(() => {
    void (async () => {
      try {
        const caps = await api.getExecutionCapabilities();
        setExecutionCapabilities(caps);
        setCapabilitiesError(null);
      } catch (err) {
        setCapabilitiesError(
          err instanceof Error ? err.message : "Execution service unavailable.",
        );
        setExecutionCapabilities(null);
      }
    })();
  }, [api]);

  const commit = useCallback(() => setWorkspace((w) => ({ ...w })), []);

  const handleOpenFile = useCallback(
    (path: string) => {
      const file = workspace.files[path];
      if (!file) return;
      // Persist the currently editing buffer before switching (preserve unsaved work).
      if (activePath) {
        setBuffers((prev) => ({ ...prev, [activePath]: editorValue }));
      }
      openFile(workspace, path); // sets workspace.activeFileId + openedFileIds
      const newBuffer = buffers[path] ?? file.content;
      setEditorValue(newBuffer);
      setLanguage(file.language);
      setDiagnostics([]);
      setExecutionOutput(null);
      commit();
    },
    [workspace, activePath, buffers, editorValue, commit],
  );

  const handleSetContent = useCallback(
    (path: string, content: string) => {
      setBuffers((prev) => ({ ...prev, [path]: content }));
      setFileContent(workspace, path, content);
      // Opening a newly created file makes it active.
      if (workspace.activeFileId !== path) {
        openFile(workspace, path);
      }
      commit();
    },
    [workspace, commit],
  );

  const handleEditorChange = useCallback(
    (value: string) => {
      if (!activePath) return;
      setEditorValue(value);
      setBuffers((prev) => ({ ...prev, [activePath]: value }));
      setFileContent(workspace, activePath, value);
      commit();
    },
    [activePath, workspace, commit],
  );

  const handleCloseTab = useCallback((path: string) => {
    setBuffers((prev) => { const next = { ...prev }; delete next[path]; return next; });
    closeFile(workspace, path);
    commit();
  }, [workspace, commit]);

  const contextResult = useMemo<ReturnType<typeof buildContextFromEditorState> | null>(() => {
    const active = activeFile;
    if (!active) return null;
    return buildContextFromEditorState({
      workspaceId: workspace.id,
      activeFilePath: active.path,
      activeContent: editorValue,
      activeLanguage: active.language,
      cursor,
      selection,
      openFiles: openedFiles.map((f) => ({ path: f.path, language: f.language, dirty: f.dirty, content: buffers[f.path] ?? f.content })),
      diagnostics,
      executionOutput,
      relatedFiles: [],
      taskContext: {
        courseId: courseId ?? null,
        lessonId: lessonId ?? null,
        trackKey: trackKey ?? null,
        featureId: featureId ?? null,
        exerciseTitle: exerciseTitle ?? null,
      },
    });
  }, [workspace, activeFile, editorValue, cursor, selection, openedFiles, buffers, diagnostics, executionOutput, courseId, lessonId, trackKey, featureId, exerciseTitle]);

  const handleAskAI = useCallback(async () => {
    if (!aiInput.trim()) return;
    if (!contextResult) return;
    const { context, sizeBytes } = contextResult;
    if (sizeBytes > IDE_LIMITS.MAX_PAYLOAD_BYTES) {
      setAiError("Context payload too large to send to the AI tutor.");
      return;
    }
    setAiSending(true);
    setAiError("");
    try {
      const summary = serializeContextForRequest(context);
      const question = `${aiInput.trim()}\n\n[IDE context attached]\n${summary}`;
      let reply: ChatMessage;
      if (conversationId) {
        reply = await api.tutorAsk(
          conversationId,
          question,
          courseId ?? null,
          lessonId ?? null,
          "standard",
          trackKey ?? null,
          undefined,
          context,
        );
      } else {
        const conv = await api.createConversation(`IDE · ${exerciseTitle ?? "Programming"}`, courseId ?? null);
        setConversationId(conv.id);
        reply = await api.tutorAsk(
          conv.id,
          question,
          courseId ?? null,
          lessonId ?? null,
          "standard",
          trackKey ?? null,
          undefined,
          context,
        );
      }
      void reply;
    } catch (err) {
      setAiError(err instanceof Error ? err.message : "The tutor could not respond.");
    } finally {
      setAiSending(false);
    }
  }, [aiInput, contextResult, conversationId, courseId, lessonId, trackKey, exerciseTitle, api]);

  /* ---- Execution (TASK 15) ---- */

  const executableLanguages = useMemo(() => {
    if (!executionCapabilities) return [];
    return executionCapabilities.languages.filter((l) => l.available && l.isExecutable);
  }, [executionCapabilities]);

  const currentLanguageMeta = useMemo(() => {
    if (!executionCapabilities) return null;
    return executionCapabilities.languages.find((l) => l.id === language) ?? null;
  }, [executionCapabilities, language]);

  const runDisabled = useMemo(() => {
    if (!isAuthenticated) return true;
    if (!activePath) return true;
    if (!currentLanguageMeta) return true;
    if (!currentLanguageMeta.available) return true;
    if (
      currentExecutionId &&
      executionStatus &&
      executionStatus !== "SUCCEEDED" &&
      executionStatus !== "FAILED" &&
      executionStatus !== "TIMED_OUT" &&
      executionStatus !== "CANCELLED" &&
      executionStatus !== "REJECTED"
    )
      return true;
    if (capabilitiesError) return true;
    return false;
  }, [
    isAuthenticated,
    activePath,
    currentLanguageMeta,
    currentExecutionId,
    executionStatus,
    capabilitiesError,
  ]);

  const statusBadgeClass = useMemo(() => {
    switch (executionStatus) {
      case "SUCCEEDED":
        return "bg-green/10 text-green";
      case "FAILED":
      case "REJECTED":
        return "bg-red/10 text-red";
      case "TIMED_OUT":
        return "bg-orange/10 text-orange";
      case "CANCELLED":
        return "bg-gray/10 text-gray";
      default:
        return "bg-blue/10 text-blue";
    }
  }, [executionStatus]);

  const loadCapabilities = useCallback(async () => {
    try {
      const caps = await api.getExecutionCapabilities();
      setExecutionCapabilities(caps);
      setCapabilitiesError(null);
    } catch (err) {
      setCapabilitiesError(err instanceof Error ? err.message : "Execution service unavailable.");
      setExecutionCapabilities(null);
    }
  }, [api]);

  const handleRun = useCallback(async () => {
    if (!activePath) return;
    const lang = currentLanguageMeta;
    if (!lang || !lang.available) return;

    // Gather authorized source files from the current workspace buffers.
    const opened = getOpenedFiles(workspace);
    const files = opened.map((f) => ({
      path: f.path,
      content: buffers[f.path] ?? f.content,
    }));

    // Persist the current buffer before submitting (never overwrite unsaved work).
    if (activePath) {
      setBuffers((prev) => ({ ...prev, [activePath]: editorValue }));
    }

    setExecutionStatus("ACCEPTED");
    setExecutionStdout(null);
    setExecutionStderr(null);
    setExecutionExitCode(null);
    setExecutionDiagnostics([]);

    try {
      const result = await api.submitExecution(
        lang.id,
        activePath,
        files,
        workspace.id ?? null,
        `ide-${crypto.randomUUID?.() ?? Date.now()}`,
      );
      setCurrentExecutionId(result.executionId);
      setExecutionStatus(result.status);
      setIsPolling(true);
      void pollExecution();
    } catch (err) {
      setExecutionStatus("REJECTED");
      setExecutionStderr(err instanceof Error ? err.message : "Execution submission failed.");
    }
  }, [api, activePath, currentLanguageMeta, workspace, buffers, editorValue]);

  const handleCancel = useCallback(async () => {
    if (!currentExecutionId) return;
    try {
      await api.cancelExecution(currentExecutionId);
      setExecutionStatus("CANCELLED");
      setIsPolling(false);
    } catch (err) {
      setExecutionStderr(err instanceof Error ? err.message : "Cancellation failed.");
    }
  }, [api, currentExecutionId]);

  const pollExecution = useCallback(async () => {
    if (!currentExecutionId || !isPolling) return;
    try {
      const job = await api.getExecution(currentExecutionId);
      setExecutionStatus(job.status);
      setExecutionExitCode(job.exitCode ?? null);
      setExecutionStdout(job.stdout ?? null);
      setExecutionStderr(job.stderr ?? null);
      setExecutionDiagnostics(job.diagnostics ?? []);

      const terminal = [
        "SUCCEEDED", "FAILED", "TIMED_OUT", "CANCELLED", "REJECTED",
      ];
      if (terminal.includes(job.status)) {
        setIsPolling(false);
        // Refresh the output panel from the dedicated endpoint for completeness.
        try {
          const out = await api.getExecutionOutput(currentExecutionId);
          setExecutionStdout(out.stdout ?? null);
          setExecutionStderr(out.stderr ?? null);
          setExecutionExitCode(out.exitCode ?? null);
        } catch {
          // Output already available from the job record.
        }
        return;
      }
      // Poll again after a short delay while the job is active.
      setTimeout(() => {
        void pollExecution();
      }, 1500);
    } catch (err) {
      setIsPolling(false);
      setExecutionStderr(err instanceof Error ? err.message : "Could not retrieve execution status.");
    }
  }, [api, currentExecutionId, isPolling]);

  /* Stop polling when the component unmounts or execution ends. */
  useEffect(() => {
    return () => {
      setIsPolling(false);
    };
  }, []);

  const activeBuffer = buffers[activePath ?? ""] ?? activeFile?.content ?? editorValue;

  return (
    <Shell padded={false}>
      <PageContainer>
        <PageHeader
          title="Programming IDE"
          description="In-browser code editor with file management and AI Tutor context."
          actions={
            <Link
              href=".."
              className="inline-flex items-center gap-2 text-sm font-semibold text-baby-blue-text hover:text-baby-blue-deep underline"
            >
              <CompassIcon size={16} /> Back to Programming
            </Link>
          }
        />

        {!isAuthenticated ? (
          <Alert tone="info" title="Workspace ready">
            Sign in to persist your projects across sessions. Demo workspaces are isolated to this browser.
          </Alert>
        ) : null}

        {!aiStatus?.configured && (
          <Alert tone="info" title="AI tutor not configured">
            The IDE is fully functional. AI assistance requires a configured provider (arrives separately). No fake AI responses are generated.
          </Alert>
        )}

        <div className="flex flex-col h-[calc(100vh-140px)]">
          <EditorTabs
            files={openedFiles}
            activePath={activePath}
            onSelect={handleOpenFile}
            onClose={handleCloseTab}
          />

          <div className="flex-1 flex overflow-hidden">
            <FileExplorer
              workspace={workspace}
              onChange={commit}
              onOpenFile={handleOpenFile}
              onSetContent={handleSetContent}
              onActiveFileChange={() => {}}
              className="border-r border-border"
            />

            <div className="flex-1 flex flex-col min-w-0 border-l border-border bg-surface">
              <CodeEditor
                value={activeBuffer}
                language={language}
                readOnly={!isAuthenticated}
                onChange={handleEditorChange}
                onCursorChange={setCursor}
                onSelectionChange={setSelection}
                diagnostics={diagnostics}
                data-testid="ide-editor"
              />
              <IDEStatusBar
                language={language}
                cursor={cursor}
                readOnly={!isAuthenticated}
                dirty={activeFile?.dirty ?? false}
              />
            </div>

            <aside className="w-80 border-l border-border bg-surface-secondary/40 flex flex-col">
              <div className="border-b border-border p-3 bg-surface-secondary/60 flex items-center justify-between">
                <span className="font-semibold text-ink">AI Tutor context</span>
                <Button variant="ghost" size="icon" onClick={() => setShowContextPanel(!showContextPanel)}>
                  {showContextPanel ? <EyeIcon size={14} className="rotate-180" /> : <EyeIcon size={14} />}
                </Button>
              </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {showContextPanel && contextResult && (
                  <IDEContextPanel context={contextResult} onCopy={() => {}} />
                )}

                <div className="border border-border rounded-lg p-3 bg-surface">
                  <label className="block text-xs font-semibold text-muted mb-2 uppercase tracking-wider">Ask the tutor about your code</label>
                  <textarea
                    value={aiInput}
                    onChange={(e) => setAiInput(e.target.value)}
                    placeholder="E.g. “Explain this function” or “Why is line 5 failing?”"
                    className="w-full min-h-[80px] rounded-md border border-border bg-white text-ink px-3 py-2 text-sm focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/40"
                    rows={3}
                  />
                  {contextResult && (
                    <p className="text-[10px] text-muted mt-1">
                      Context: {(contextResult.sizeBytes / 1024).toFixed(2)} KiB · {contextResult.secretsRedactedCount} secret(s) redacted
                    </p>
                  )}
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={handleAskAI}
                    disabled={aiSending || !aiInput.trim() || !aiStatus?.configured || !contextResult}
                    className="w-full mt-2"
                  >
                    {aiSending ? "Sending…" : aiStatus?.configured ? "Ask tutor" : "AI not configured"}
                  </Button>
                  {aiError && <Alert tone="error" title="Tutor error">{aiError}</Alert>}
                </div>

                <div className="border border-border rounded-lg p-3 bg-surface">
                  <label className="block text-xs font-semibold text-muted mb-2 uppercase tracking-wider">Related simulation</label>
                  <p className="text-xs text-muted mb-2">
                    Open a TASK 13 algorithm visualization side by side with your code.
                  </p>
                  <div className="space-y-1">
                    {SIMULATION_LAUNCHES.map((sim) => (
                      <Button
                        key={sim.key}
                        variant="secondary"
                        size="sm"
                        onClick={() => {
                          window.open(`/learn/programming/workspace/programming/simulations?sim=${sim.key}`, "_blank");
                        }}
                        className="w-full text-left text-xs"
                      >
                        <SparkIcon size={12} className="mr-2" /> {sim.label}
                      </Button>
                    ))}
                  </div>
                  <p className="text-[10px] text-muted mt-2">
                    Simulation state is preserved in its own view; switch freely between IDE and simulation.
                  </p>
                </div>
              </div>

              <div className="border-t border-border p-3 bg-surface-secondary/60 flex flex-col space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-semibold text-muted uppercase tracking-wider">Language</span>
                  <select
                    value={language}
                    onChange={(e) => {
                      setLanguage(e.target.value as typeof language);
                      setExecutionStatus(null);
                      setExecutionStdout(null);
                      setExecutionStderr(null);
                      setExecutionExitCode(null);
                      setExecutionDiagnostics([]);
                      setCurrentExecutionId(null);
                    }}
                    disabled={!isAuthenticated || !!capabilitiesError}
                    className="text-xs rounded border border-border bg-surface px-2 py-1 text-ink"
                  >
                    {executionCapabilities?.languages.map((l) => (
                      <option key={l.id} value={l.id} disabled={!l.available}>
                        {l.name}{!l.available ? " (unavailable)" : ""}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="flex items-center gap-2">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={handleRun}
                    disabled={runDisabled}
                    className="flex-1 text-xs"
                  >
                    {executionStatus && executionStatus !== "SUCCEEDED" && executionStatus !== "FAILED" && executionStatus !== "TIMED_OUT" && executionStatus !== "CANCELLED" && executionStatus !== "REJECTED"
                      ? "Running…"
                      : "Run"}
                  </Button>
                  <Button
                    variant="destructive"
                    size="sm"
                    onClick={handleCancel}
                    disabled={!currentExecutionId || isPolling === false}
                    className="text-xs"
                  >
                    Stop
                  </Button>
                </div>

                {capabilitiesError && (
                  <div className="rounded border border-destructive/20 bg-destructive/10 p-2 text-[10px] text-destructive">
                    {capabilitiesError}
                  </div>
                )}

                {executionStatus && (
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-semibold text-muted uppercase tracking-wider">Status</span>
                    <span
                      className={`text-xs font-semibold px-2 py-0.5 rounded ${statusBadgeClass}`}
                    >
                      {executionStatus}
                    </span>
                  </div>
                )}

                {executionExitCode !== null && executionExitCode !== undefined && (
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-semibold text-muted uppercase tracking-wider">Exit code</span>
                    <span className="text-xs font-mono">{executionExitCode}</span>
                  </div>
                )}

                {executionDiagnostics.length > 0 && (
                  <div className="border border-red/20 rounded bg-red/5 p-2">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-[10px] font-semibold text-red uppercase tracking-wider">Diagnostics</span>
                    </div>
                    {executionDiagnostics.slice(0, 5).map((d) => (
                      <div key={d.id} className="text-[10px] text-red/90 leading-snug">
                        <span className="font-mono">{d.filePath}:{d.line}:{d.column}</span>{" "}
                        <span className="font-semibold">{d.severity}</span>: {d.message}
                      </div>
                    ))}
                    {executionDiagnostics.length > 5 && (
                      <div className="text-[10px] text-muted mt-1">
                        …and {executionDiagnostics.length - 5} more
                      </div>
                    )}
                  </div>
                )}

                {(executionStdout || executionStderr) && (
                  <div className="border border-border rounded bg-surface-secondary p-2">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-[10px] font-semibold text-muted uppercase tracking-wider">Output</span>
                    </div>
                    {executionStdout && (
                      <div className="text-[10px] text-green/90 font-mono break-all mb-1">{executionStdout}</div>
                    )}
                    {executionStderr && (
                      <div className="text-[10px] text-red/90 font-mono break-all">{executionStderr}</div>
                    )}
                  </div>
                )}

                {!executionStatus && !capabilitiesError && executionCapabilities && (
                  <div className="rounded border border-border/50 bg-surface/50 p-2 text-[10px] text-muted">
                    Sandbox: {executionCapabilities.sandbox_backend}
                    {executionCapabilities.sandbox_hardened ? " (hardened)" : " (basic)"}
                  </div>
                )}
              </div>
            </aside>
          </div>
        </div>
      </PageContainer>
    </Shell>
  );
}
