"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { CloseIcon, SparkIcon, BookIcon, TrashIcon, EditIcon, StopIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { useAuth } from "@/components/AuthContext";
import { cn } from "@/lib/cn";
import type { ChatMessage, Conversation, Attachment } from "@/lib/types";
import { ChatMessage as ChatBubble } from "@/components/ChatMessage";
import { ConversationComposer } from "@/components/ConversationComposer";
import { Dialog } from "@/components/Dialog";
import { Field, inputClasses } from "@/components/Field";
import { AgentCommandPalette, AgentCommandPaletteTrigger } from "@/components/AgentCommandPalette";
import { AgentActionDisplay } from "@/components/AgentActionDisplay";
import { VoiceInteraction } from "@/components/VoiceInteraction";
import { useAgentActionExecutor } from "@/lib/agent-executor";
import type { AgentAction } from "@/lib/agent-actions";

interface AiPanelProps {
  open: boolean;
  onClose: () => void;
  courseId?: number | null;
  lessonId?: number | null;
  lessonTitle?: string | null;
}

interface AIStatus {
  configured: boolean;
  provider: string | null;
  message: string | null;
}

interface ExplanationMode {
  id: string;
  mode: "explain" | "simplify" | "step_by_step" | "examples" | "practice" | "summary" | "misconception";
  label: string;
  defaultQuestion: string;
}

type AiMode = "standard" | "pro_max";

interface AiModeOption {
  id: AiMode;
  label: string;
  description: string;
}

// --- Adaptive teaching loop types ---

type AdaptivePhase = "understand" | "teach" | "test" | "diagnose" | "adapt" | "track";

interface AdaptiveQuestion {
  id: number;
  session_id: number;
  question_text: string;
  question_type: string;
  options: string[] | null;
  correct_answer: string | null;
  points: number;
  order_index: number;
  is_ai_generated: boolean;
}

interface AdaptiveSource {
  citation_id: number;
  document_title: string;
  section?: string;
  page?: number;
}

interface AdaptiveSessionState {
  sessionId: number | null;
  phase: AdaptivePhase;
  explanation: string | null;
  question: AdaptiveQuestion | null;
  diagnosis: {
    is_correct: boolean | null;
    is_partial: boolean;
    issue_type: string | null;
    explanation: string | null;
    recommended_action: string | null;
  } | null;
  adaptedExplanation: string | null;
  sources: AdaptiveSource[] | null;
  can_retry: boolean;
  can_continue: boolean;
  can_exit: boolean;
  message: string;
  loading: boolean;
  error: string | null;
}

const AI_MODES: AiModeOption[] = [
  {
    id: "standard",
    label: "Standard",
    description: "Fast, source-grounded answers for everyday questions.",
  },
  {
    id: "pro_max",
    label: "Pro Max",
    description: "Deeper evidence and step-by-step explanations for difficult questions. May use more AI resources.",
  },
];

const EXPLANATION_MODES: ExplanationMode[] = [
  { id: "explain", mode: "explain", label: "Explain clearly", defaultQuestion: "Explain the key ideas of this lesson." },
  { id: "simplify", mode: "simplify", label: "Explain simply", defaultQuestion: "Explain this lesson in simple terms, as if I'm new to the topic." },
  { id: "step_by_step", mode: "step_by_step", label: "Step by step", defaultQuestion: "Break this lesson down into easy-to-follow steps." },
  { id: "examples", mode: "examples", label: "Practical examples", defaultQuestion: "Give me concrete, practical examples from this lesson." },
  { id: "practice", mode: "practice", label: "Practice questions", defaultQuestion: "Create practice questions I can use to check my understanding of this lesson." },
  { id: "summary", mode: "summary", label: "Summarize", defaultQuestion: "Summarize the most important points of this lesson." },
  { id: "misconception", mode: "misconception", label: "Clear up misconceptions", defaultQuestion: "What are common misconceptions about this lesson, and how do I avoid them?" },
];

const MAX_FILE_SIZE = 10 * 1024 * 1024;

export function AiPanel({ open, onClose, courseId, lessonId, lessonTitle }: AiPanelProps) {
  const { apiFetch } = useAuth();
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState("");
  const [aiStatus, setAIStatus] = useState<AIStatus | null>(null);
  const [aiStatusLoading, setAIStatusLoading] = useState(true);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [mode, setMode] = useState<ExplanationMode["mode"]>("explain");
  const [userMode, setUserMode] = useState<AiMode>("standard");
  const [attachments, setAttachments] = useState<Attachment[]>([]);

  // --- Adaptive teaching state ---
  const [adaptive, setAdaptive] = useState<AdaptiveSessionState>({
    sessionId: null,
    phase: "understand",
    explanation: null,
    question: null,
    diagnosis: null,
    adaptedExplanation: null,
    sources: null,
    can_retry: false,
    can_continue: false,
    can_exit: true,
    message: "",
    loading: false,
    error: null,
  });
  const [adaptiveOpen, setAdaptiveOpen] = useState(false);

  const aiMode = useMemo<AiMode>(() => {
    if (!conversation) return userMode;
    const saved = localStorage.getItem(`aqvera:ai-mode:${conversation.id}`);
    if (saved === "standard" || saved === "pro_max") return saved;
    return userMode;
  }, [conversation, userMode]);

  useEffect(() => {
    if (!conversation) return;
    localStorage.setItem(`aqvera:ai-mode:${conversation.id}`, userMode);
  }, [conversation, userMode]);
  const [uploading, setUploading] = useState(false);
  const [stopGeneration, setStopGeneration] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);
  const [renameOpen, setRenameOpen] = useState(false);
  const [renameInput, setRenameInput] = useState("");
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);
  const [pendingAction, setPendingAction] = useState<AgentAction | null>(null);
  const [actionStatus, setActionStatus] = useState<"executing" | "completed" | "failed" | "needs_confirmation" | null>(null);
  const [actionResult, setActionResult] = useState<{ data?: unknown; error?: string; navigationUrl?: string } | null>(null);
  const { executeAction } = useAgentActionExecutor();

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch("/api/conversations/ai-status");
        if (!res.ok || cancelled) return;
        const data = (await res.json()) as AIStatus;
        if (cancelled) return;
        setAIStatus(data);
      } catch {
        // status is informational
      } finally {
        if (!cancelled) setAIStatusLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch]);

  const loadMessages = useCallback(async (id: number) => {
    try {
      const res = await apiFetch(`/api/conversations/${id}`);
      if (!res.ok) throw new Error("Could not load conversation.");
      const data = (await res.json()) as Conversation & { messages?: ChatMessage[] };
      setMessages((data.messages ?? []).map((m) => ({ ...m, status: "complete" as const })));
    } catch {
      setError("Could not load conversation history.");
    }
  }, [apiFetch]);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    void (async () => {
      if (courseId) {
        try {
          const res = await apiFetch(`/api/conversations?course_id=${courseId}&limit=1`);
          let data: Conversation[] = [];
          if (res.ok) {
            data = (await res.json()) as Conversation[];
          }
          if (!cancelled && data.length > 0) {
            setConversation(data[0]);
            void loadMessages(data[0].id);
          } else if (!cancelled) {
            setConversation(null);
            setMessages([]);
          }
        } catch {
          // conversation lookup failed; user can retry
        }
      } else if (!cancelled) {
        setConversation(null);
        setMessages([]);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [open, courseId, apiFetch, loadMessages]);

  const scrollToBottom = useCallback(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, []);

  useEffect(() => {
    if (sending) {
      scrollToBottom();
    }
  }, [sending, scrollToBottom]);

  async function handleAddAttachment(file: File) {
    if (file.size > MAX_FILE_SIZE) {
      setError("File is too large. Maximum size is 10 MB.");
      return;
    }
    const id = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
    const attachment: Attachment = {
      id,
      original_filename: file.name,
      content_type: file.type,
      file_size_bytes: file.size,
      status: "uploading",
    };
    setAttachments((current) => [...current, attachment]);
    setUploading(true);

    try {
      const formData = new FormData();
      formData.append("file", file);
      if (courseId) {
        formData.append("course_id", String(courseId));
      }
      const res = await apiFetch("/api/materials/upload", {
        method: "POST",
        body: formData,
      });
      if (!res.ok) throw new Error("Upload failed.");
      const data = await res.json();
      setAttachments((current) =>
        current.map((a) =>
          a.id === id
            ? { ...a, status: "uploaded" as const, material_id: data.id }
            : a
        )
      );
    } catch (uploadError) {
      setAttachments((current) =>
        current.map((a) =>
          a.id === id ? { ...a, status: "failed" as const, error: "Upload failed." } : a
        )
      );
      setError(
        uploadError instanceof Error ? uploadError.message : "Attachment upload failed."
      );
    } finally {
      setUploading(false);
    }
  }

  function handleRemoveAttachment(id: string) {
    setAttachments((current) => current.filter((a) => a.id !== id));
  }

  async function sendMessage() {
    const question = input.trim();
    if (!question && attachments.length === 0) return;
    if (sending || uploading) return;
    if (attachments.some((a) => a.status === "uploading")) {
      setError("Wait for the attachment upload to finish before sending.");
      return;
    }
    if (attachments.some((a) => a.status === "failed")) {
      setError("Remove the failed attachment or add it again before sending.");
      return;
    }

    setSending(true);
    setStopGeneration(false);
    setError("");
    const controller = new AbortController();
    abortRef.current = controller;

    let activeConversation = conversation;
    let persisted = false;
    const pendingAttachments = attachments.map((a) => ({ ...a }));
    const tempId = `temp-${Date.now()}-${Math.random().toString(36).slice(2)}`;
    const activeMessageId = editingId ?? tempId;

    try {
      if (!activeConversation) {
        const titleSource =
          question || pendingAttachments[0]?.original_filename || "New conversation";
        const createRes = await apiFetch("/api/conversations", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title: titleSource.length > 60 ? `${titleSource.slice(0, 57)}…` : titleSource,
            course_id: courseId ?? null,
          }),
          signal: controller.signal,
        });
        if (!createRes.ok) throw new Error("Could not start a conversation.");
        activeConversation = (await createRes.json()) as Conversation;
        setConversation(activeConversation);
      }

      const userMessage: ChatMessage = {
        id: activeMessageId,
        role: "user",
        content: question,
        conversation_id: activeConversation.id,
        attachments: pendingAttachments,
        status: "sending",
      };

      if (editingId !== null) {
        setMessages((current) => {
          const idx = current.findIndex((m) => m.id === editingId);
          if (idx === -1) return [...current, userMessage];
          return [
            ...current.slice(0, idx),
            { ...current[idx], content: question, status: "sending" },
          ];
        });
        const patchRes = await apiFetch(
          `/api/conversations/${activeConversation.id}/messages/${editingId}`,
          {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ content: question }),
            signal: controller.signal,
          }
        );
        if (!patchRes.ok) throw new Error("Your edited message could not be saved.");
        const savedEdit = (await patchRes.json()) as ChatMessage;
        const truncateRes = await apiFetch(
          `/api/conversations/${activeConversation.id}/messages/${editingId}/following`,
          { method: "DELETE", signal: controller.signal }
        );
        if (!truncateRes.ok) throw new Error("The conversation could not be updated.");
        persisted = true;
        setEditingId(null);
        setMessages((current) =>
          current.map((m) =>
            m.id === editingId
              ? { ...savedEdit, attachments: pendingAttachments, status: "complete" }
              : m
          )
        );
      } else {
        setMessages((current) => [...current, userMessage]);
        const userRes = await apiFetch(
          `/api/conversations/${activeConversation.id}/messages`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              role: "user",
              content: question,
              attachments: pendingAttachments,
            }),
            signal: controller.signal,
          }
        );
        if (!userRes.ok) throw new Error("Your message could not be saved.");
        const savedUserMessage = (await userRes.json()) as ChatMessage;
        persisted = true;
        setMessages((current) =>
          current.map((m) =>
            m.id === tempId
              ? { ...savedUserMessage, attachments: pendingAttachments, status: "complete" }
              : m
          )
        );
      }

      setInput("");
      setAttachments([]);

      if (!aiStatus?.configured) {
        setError(
          "No live AI provider is configured. Your message is saved, but an answer cannot be generated yet."
        );
        return;
      }

      const materialIds = pendingAttachments
        .map((a) => a.material_id)
        .filter((id): id is number => typeof id === "number");
      const aiQuestion =
        question || "Please analyze the attached material and explain its key points.";

      const aiRes = await apiFetch("/ai/tutor/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          conversation_id: activeConversation.id,
          question: aiQuestion,
          course_id: activeConversation.course_id,
          lesson_id: lessonId ?? null,
          mode: aiMode === "pro_max" ? "pro_max" : mode,
          material_ids: materialIds,
        }),
        signal: controller.signal,
      });
      if (!aiRes.ok) throw new Error("The AI tutor could not answer. Your message was saved.");
      const aiData = (await aiRes.json()) as ChatMessage;
      if (controller.signal.aborted) return;

      setMessages((current) => [...current, { ...aiData, status: "complete" }]);
    } catch (sendError) {
      if (sendError instanceof DOMException && sendError.name === "AbortError") {
        return;
      }
      setError(
        sendError instanceof Error ? sendError.message : "Your message could not be sent."
      );
      if (!persisted) {
        setMessages((current) =>
          current.map((m) =>
            m.id === activeMessageId ? { ...m, status: "sending_error" } : m
          )
        );
        setInput(question);
      }
    } finally {
      if (abortRef.current === controller) abortRef.current = null;
      setSending(false);
      setStopGeneration(false);
    }
  }

  // --- Adaptive teaching loop ---

  async function startAdaptiveSession() {
    if (!courseId) {
      setAdaptive((prev) => ({ ...prev, error: "No course context available for adaptive learning." }));
      return;
    }
    setAdaptive((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const res = await apiFetch("/api/adaptive/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ course_id: courseId, lesson_id: lessonId ?? null }),
      });
      if (!res.ok) throw new Error("Could not start adaptive session.");
      const data = await res.json();
      setAdaptive((prev) => ({
        ...prev,
        sessionId: data.session_id,
        phase: data.phase as AdaptivePhase,
        message: data.message,
        loading: false,
      }));
      setAdaptiveOpen(true);
      // Restore an active session after refresh: resume the current question.
      if (data.phase === "teach" || data.phase === "test") {
        await loadAdaptiveQuestion();
      }
    } catch (err) {
      setAdaptive((prev) => ({ ...prev, loading: false, error: err instanceof Error ? err.message : "Failed to start adaptive session." }));
    }
  }

  async function loadAdaptiveQuestion() {
    if (!adaptive.sessionId) return;
    setAdaptive((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const res = await apiFetch(`/adaptive/session/${adaptive.sessionId}/question`);
      if (!res.ok) throw new Error("Could not load adaptive question.");
      const data = await res.json();
      setAdaptive((prev) => ({
        ...prev,
        phase: data.phase as AdaptivePhase,
        explanation: data.explanation ?? null,
        question: data.question ? (data.question as AdaptiveQuestion) : null,
        sources: data.sources ?? null,
        message: data.message,
        loading: false,
      }));
    } catch (err) {
      setAdaptive((prev) => ({ ...prev, loading: false, error: err instanceof Error ? err.message : "Failed to load question." }));
    }
  }

  async function submitAdaptiveAnswer(answerText: string | null, selectedOption: string | null) {
    if (!adaptive.sessionId) return;
    setAdaptive((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const res = await apiFetch(`/adaptive/session/${adaptive.sessionId}/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answer_text: answerText, selected_option: selectedOption }),
      });
      if (!res.ok) throw new Error("Could not submit answer.");
      const data = await res.json();
      setAdaptive((prev) => ({
        ...prev,
        phase: data.phase as AdaptivePhase,
        diagnosis: data.diagnosis ? {
          is_correct: data.diagnosis.is_correct,
          is_partial: data.diagnosis.is_partial,
          issue_type: data.diagnosis.issue_type,
          explanation: data.diagnosis.explanation,
          recommended_action: data.diagnosis.recommended_action,
        } : null,
        adaptedExplanation: data.adapted_explanation ?? null,
        sources: data.sources ?? null,
        can_retry: data.can_retry,
        can_continue: data.can_continue,
        can_exit: data.can_exit,
        message: data.message,
        loading: false,
      }));
    } catch (err) {
      setAdaptive((prev) => ({ ...prev, loading: false, error: err instanceof Error ? err.message : "Failed to submit answer." }));
    }
  }

  async function completeAdaptiveSession() {
    if (!adaptive.sessionId) return;
    setAdaptive((prev) => ({ ...prev, loading: true }));
    try {
      const res = await apiFetch(`/adaptive/session/${adaptive.sessionId}/complete`, {
        method: "POST",
      });
      if (!res.ok) throw new Error("Could not complete session.");
      setAdaptive((prev) => ({ ...prev, loading: false, phase: "track", can_continue: true }));
      setAdaptiveOpen(false);
    } catch (err) {
      setAdaptive((prev) => ({ ...prev, loading: false, error: err instanceof Error ? err.message : "Failed to complete session." }));
    }
  }

  function exitAdaptiveSession() {
    setAdaptiveOpen(false);
    setAdaptive({
      sessionId: null,
      phase: "understand",
      explanation: null,
      question: null,
      diagnosis: null,
      adaptedExplanation: null,
      sources: null,
      can_retry: false,
      can_continue: false,
      can_exit: true,
      message: "",
      loading: false,
      error: null,
    });
  }

  function handleAdaptiveAnswerSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!adaptive.question) return;
    const form = event.currentTarget as HTMLFormElement;
    const formData = new FormData(form);
    const answerText = formData.get("adaptive-answer") as string | null;
    const selectedOption = formData.get("adaptive-option") as string | null;
    void submitAdaptiveAnswer(answerText, selectedOption);
  }

  function handleStop() {
    if (!sending) return;
    abortRef.current?.abort();
    abortRef.current = null;
    setStopGeneration(true);
    setSending(false);
    setError("Generation stopped. Any saved message remains in the conversation.");
  }

  async function handleRegenerate(message: ChatMessage) {
    if (!conversation || sending || typeof message.id !== "number") return;
    setSending(true);
    setStopGeneration(false);
    setError("");
    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const aiRes = await apiFetch("/ai/tutor/regenerate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          conversation_id: conversation.id,
          message_id: message.id,
          course_id: conversation.course_id,
          lesson_id: lessonId ?? null,
          mode: aiMode === "pro_max" ? "pro_max" : mode,
        }),
        signal: controller.signal,
      });
      if (!aiRes.ok) throw new Error("Could not regenerate response.");
      const aiData = (await aiRes.json()) as ChatMessage;
      if (controller.signal.aborted) return;
      setMessages((current) => {
        const target = current.findIndex((m) => m.id === message.id);
        if (target === -1) return current;
        return [
          ...current.slice(0, target),
          { ...aiData, status: "complete" },
        ];
      });
    } catch (regenError) {
      if (regenError instanceof DOMException && regenError.name === "AbortError") return;
      setError(
        regenError instanceof Error ? regenError.message : "Could not regenerate response."
      );
    } finally {
      if (abortRef.current === controller) abortRef.current = null;
      setSending(false);
    }
  }

  function handleEdit(message: ChatMessage) {
    if (typeof message.id !== "number") return;
    setInput(message.content);
    setEditingId(message.id);
    setError("");
  }

  function handleRename() {
    if (!conversation) return;
    setRenameInput(conversation.title);
    setRenameOpen(true);
  }

  async function saveRename() {
    if (!conversation || !renameInput.trim()) return;
    try {
      const res = await apiFetch(`/api/conversations/${conversation.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: renameInput.trim() }),
      });
      if (!res.ok) throw new Error("Could not rename conversation.");
      const updated = (await res.json()) as Conversation;
      setConversation(updated);
      setRenameOpen(false);
    } catch {
      setError("Could not rename conversation.");
    }
  }

  async function handleDelete() {
    if (!conversation) return;
    setDeletingId(conversation.id);
    try {
      const res = await apiFetch(`/api/conversations/${conversation.id}`, {
        method: "DELETE",
      });
      if (!res.ok) throw new Error("Could not delete conversation.");
      setConversation(null);
      setMessages([]);
      setError("");
    } catch {
      setError("Could not delete conversation.");
    } finally {
      setDeletingId(null);
    }
  }

  async function executeAgentAction(action: AgentAction) {
    setPendingAction(action);
    setActionStatus("executing");
    setActionResult(null);

    const result = await executeAction(action, {
      currentCourseId: courseId ?? undefined,
      currentLessonId: lessonId ?? undefined,
      currentLessonTitle: lessonTitle ?? undefined,
    });

    if (result.success) {
      setActionStatus("completed");
      setActionResult({ data: result.data, navigationUrl: result.navigationUrl });
      // If navigation happened, close the panel
      if (result.navigationUrl) {
        setTimeout(() => onClose(), 500);
      }
    } else {
      setActionStatus("failed");
      setActionResult({ error: result.error });
    }
  }

  function handleActionConfirm() {
    if (!pendingAction) return;
    // For creation actions that need confirmation, execute them
    executeAgentAction(pendingAction);
  }

  function handleActionCancel() {
    setPendingAction(null);
    setActionStatus(null);
    setActionResult(null);
  }

  if (!open) return null;

  const showWelcome = messages.length === 0;
  const canManage = Boolean(conversation);

  return (
    <div className="fixed inset-0 z-[200] flex flex-col">
      <div
        className="absolute inset-0 bg-overlay backdrop-blur-sm transition-opacity duration-300"
        onClick={onClose}
        aria-hidden="true"
      />

      <div
        ref={bottomRef}
        className="absolute right-0 top-0 bottom-0 z-[201] w-full sm:w-[520px] flex flex-col border-l border-baby-blue-deep bg-surface shadow-2xl transition-transform duration-300 transform translate-x-full sm:translate-x-0"
      >
        <div className="flex items-center justify-between border-b border-baby-blue-deep bg-baby-blue/30 px-4 py-3 shrink-0">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-baby-blue text-baby-blue-text">
              <SparkIcon size={16} />
            </div>
            <div>
              <p className="font-medium text-ink">AI study companion</p>
              <p className="text-xs text-muted">
                {aiStatusLoading ? "Checking provider…" : aiStatus?.configured ? "AI responses available" : "AI unavailable"}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {canManage && !deletingId ? (
              <>
                <button
                  type="button"
                  onClick={handleRename}
                  className="flex h-9 w-9 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface-secondary hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
                  aria-label="Rename conversation"
                >
                  <EditIcon size={16} />
                </button>
                <button
                  type="button"
                  onClick={handleDelete}
                  className="flex h-9 w-9 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface-secondary hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
                  aria-label="Delete conversation"
                >
                  <TrashIcon size={16} />
                </button>
              </>
            ) : null}
            <button
              type="button"
              onClick={() => {
                if (adaptiveOpen) {
                  setAdaptiveOpen(false);
                } else {
                  void startAdaptiveSession();
                }
              }}
              className="flex h-9 w-9 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface-secondary hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
              aria-label={adaptiveOpen ? "Close adaptive teaching" : "Start adaptive teaching"}
            >
              {adaptiveOpen ? <CloseIcon size={16} /> : <SparkIcon size={16} />}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="flex h-9 w-9 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface-secondary hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
              aria-label="Close companion"
            >
              <CloseIcon size={18} />
            </button>
            <AgentCommandPaletteTrigger onOpen={() => setCommandPaletteOpen(true)} />
          </div>
        </div>

        {lessonTitle ? (
          <div className="px-4 sm:px-6 pt-2 shrink-0">
            <div className="flex items-center gap-2 rounded-lg border border-border/60 bg-surface p-2 text-sm">
              <div className="flex h-5 w-5 items-center justify-center rounded-full bg-baby-blue text-baby-blue-text shrink-0">
                <BookIcon size={12} />
              </div>
              <p className="font-medium text-ink truncate">About this lesson: {lessonTitle}</p>
            </div>
          </div>
        ) : null}

        <div className="px-4 sm:px-6 pt-3 shrink-0">
          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted mb-2">
            Response mode
          </p>
          <div className="flex flex-wrap gap-2">
            {AI_MODES.map((item) => {
              const active = aiMode === item.id;
              const proMax = item.id === "pro_max";
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setUserMode(item.id)}
                  aria-pressed={active}
                  title={item.description}
                  className={cn(
                    "flex items-center gap-2 rounded-md border px-3 py-1.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue",
                    active
                      ? proMax
                        ? "bg-mint-surface text-dark-green border-mint-accent shadow-sm shadow-mint/30"
                        : "bg-orange-fill text-white border-orange"
                      : "bg-surface border-border text-ink hover:bg-surface-secondary hover:border-border/40",
                  )}
                >
                  <span className="text-ink">{item.label}</span>
                </button>
              );
            })}
          </div>
          <p className="mt-1.5 text-xs text-muted">
            {aiMode === "pro_max"
              ? "Pro Max draws on more verified sources and may use additional AI resources."
              : "Standard mode is source-grounded and respects your daily AI budget."}
          </p>
        </div>

        <div className="px-4 sm:px-6 pt-3 shrink-0">
          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted mb-2">
            Explain this lesson as…
          </p>
          <div className="flex flex-wrap gap-2">
            {EXPLANATION_MODES.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  setMode(item.mode);
                  setInput(item.defaultQuestion);
                }}
                className={cn(
                  "flex items-center gap-2 rounded-md border px-3 py-1.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue",
                  mode === item.mode
                    ? "bg-orange-fill text-white border-orange"
                    : "bg-surface border-border text-ink hover:bg-surface-secondary hover:border-border/40",
                )}
              >
                <span className="text-ink">{item.label}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-4 sm:p-6">
          {error ? (
            <div className="mb-4 rounded-lg border border-orange-deep/40 bg-orange-light/60 p-3 text-sm">
              <p className="font-semibold text-ink">{error}</p>
              <button
                type="button"
                onClick={() => {
                  setError("");
                  if (courseId) {
                    void (async () => {
                      try {
                        const res = await apiFetch(`/api/conversations?course_id=${courseId}&limit=1`);
                        let data: Conversation[] = [];
                        if (res.ok) {
                          data = (await res.json()) as Conversation[];
                        }
                        if (data.length > 0) {
                          setConversation(data[0]);
                          void loadMessages(data[0].id);
                        } else {
                          setError("No conversation found for this course.");
                        }
                      } catch {
                        setError("Could not reload conversation. Try again.");
                      }
                    })();
                  }
                }}
                className="mt-2 font-semibold underline underline-offset-4 hover:text-ink"
              >
                Try again
              </button>
            </div>
          ) : null}

          {pendingAction && actionStatus && (
            <AgentActionDisplay
              action={pendingAction.type}
              status={actionStatus}
              description={pendingAction.type === "create_study_plan" ? "Create a personalized study plan?" : 
                          pendingAction.type === "create_flashcards" ? "Generate flashcards from this course?" :
                          pendingAction.type === "create_quiz" ? "Create a practice quiz?" :
                          pendingAction.type === "save_bookmark" ? "Save this position as a bookmark?" : undefined}
              resultData={actionResult?.data as Record<string, unknown> | unknown[] | undefined}
              error={actionResult?.error}
              navigationUrl={actionResult?.navigationUrl}
              onConfirm={handleActionConfirm}
              onCancel={handleActionCancel}
            />
          )}

          <div className="flex flex-col gap-4">
            {showWelcome ? (
              <div className="rounded-lg border border-border bg-surface p-4 sm:p-6">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-baby-blue/50 text-ink">
                    <SparkIcon size={20} />
                  </div>
                  <div>
                    <h3 className="font-semibold text-ink">AQVERA AI learning companion</h3>
                    <p className="text-sm text-muted">
                      Ask about a concept, work through a problem, or review a topic. Answers are
                      grounded in your course materials when a provider is configured.
                    </p>
                  </div>
                </div>
                <div className="mt-4">
                  <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted mb-2">
                    Suggested prompts
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {EXPLANATION_MODES.map((item) => (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => {
                          setMode(item.mode);
                          setInput(item.defaultQuestion);
                        }}
                        className="rounded-md border border-border px-3 py-2 text-left text-xs text-muted transition-colors hover:border-border/40 hover:bg-surface-secondary hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
                      >
                        {item.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            ) : null}

            {messages.map((message) => (
              <ChatBubble
                key={message.id}
                message={message}
                isUser={message.role === "user"}
                onRegenerate={message.role === "assistant" ? handleRegenerate : undefined}
                onEdit={message.role === "user" ? handleEdit : undefined}
              />
            ))}

            {sending ? (
              <div className="flex gap-3">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-surface-secondary text-ink">
                  <SparkIcon size={16} />
                </span>
                <div className="rounded-xl rounded-tl-none border border-border bg-surface px-4 py-3">
                  <div className="flex items-center gap-2 text-xs text-muted">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-orange-fill motion-reduce:animate-none" />
                    {stopGeneration ? "Stopping…" : aiStatus?.configured ? "Thinking…" : "Saving message…"}
                  </div>
                  {stopGeneration ? (
                    <Button variant="ghost" size="sm" onClick={handleStop} disabled={!sending}>
                      <StopIcon size={14} />
                      Stop
                    </Button>
                  ) : null}
                </div>
              </div>
            ) : null}

            <div ref={bottomRef} />
          </div>
        </div>

        {adaptiveOpen && (
          <div className="px-4 sm:px-6 pt-4 shrink-0">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-ink text-sm">Adaptive teaching</h3>
              <button
                type="button"
                onClick={exitAdaptiveSession}
                className="text-xs font-medium text-muted underline underline-offset-4 hover:text-ink hover:underline"
              >
                Exit
              </button>
            </div>

            {adaptive.error ? (
              <div className="mb-3 rounded-lg border border-orange-deep/40 bg-orange-light/60 p-3 text-sm">
                <p className="font-semibold text-ink">{adaptive.error}</p>
                <button
                  type="button"
                  onClick={() => setAdaptive((prev) => ({ ...prev, error: null }))}
                  className="mt-2 font-semibold underline underline-offset-4 hover:text-ink"
                >
                  Dismiss
                </button>
              </div>
            ) : null}

            {adaptive.sessionId && (
              <>
                <div className="mb-3 rounded-lg border border-border bg-surface p-3 text-sm">
                  <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-1">
                    Phase: {adaptive.phase}
                  </p>
                  <p className="text-ink">{adaptive.message}</p>
                  {adaptive.explanation && (
                    <div className="mt-2 rounded-lg border border-border bg-surface-secondary p-2">
                      <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-1">
                        Explanation
                      </p>
                      <p className="text-xs text-ink leading-relaxed">{adaptive.explanation}</p>
                    </div>
                  )}
                  {adaptive.sources && adaptive.sources.length > 0 && (
                    <div className="mt-2">
                      <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-1">
                        Sources
                      </p>
                      <ul className="text-xs space-y-1 text-ink">
                        {adaptive.sources.map((source: AdaptiveSource, idx: number) => (
                          <li key={idx} className="flex items-start gap-1">
                            <span className="font-medium text-blue">[{source.citation_id}]</span>
                            <span>{source.document_title}</span>
                            {source.section ? ` · ${source.section}` : ""}
                            {source.page ? ` · p. ${source.page}` : ""}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                {adaptive.phase === "test" && adaptive.question && (
                  <form onSubmit={handleAdaptiveAnswerSubmit} className="space-y-3">
                    <div className="rounded-lg border border-border bg-surface p-3">
                      <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-2">
                        Comprehension check
                      </p>
                      <p className="text-sm text-ink leading-relaxed">{adaptive.question.question_text}</p>
                      {adaptive.question.question_type === "multiple_choice" && adaptive.question.options && (
                        <div className="mt-3 space-y-2">
                          {adaptive.question.options.map((opt, idx) => (
                            <label key={idx} className="flex items-center gap-2 cursor-pointer text-sm">
                              <input
                                type="radio"
                                name="adaptive-option"
                                value={opt}
                                className="h-4 w-4 accent-orange"
                              />
                              {opt}
                            </label>
                          ))}
                        </div>
                      )}
                      {adaptive.question.question_type === "short_answer" || adaptive.question.question_type === "numerical" ? (
                        <Field id="adaptive-answer" label="Your answer">
                          {({ id, "aria-describedby": describedBy, "aria-invalid": ariaInvalid, required }) => (
                            <input
                              id={id}
                              type="text"
                              className={inputClasses}
                              autoComplete="off"
                              aria-describedby={describedBy}
                              aria-invalid={ariaInvalid}
                              required={required}
                            />
                          )}
                        </Field>
                      ) : null}
                    </div>
                    <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-2">
                      <Button type="button" variant="secondary" onClick={exitAdaptiveSession} disabled={adaptive.loading}>
                        Skip
                      </Button>
                      <Button type="submit" loading={adaptive.loading} disabled={adaptive.loading}>
                        Submit answer
                      </Button>
                    </div>
                  </form>
                )}

                {adaptive.diagnosis && (
                  <div className="mt-3 rounded-lg border border-border bg-surface p-3">
                    <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-2">
                      Diagnosis
                    </p>
                    <div className="flex items-start gap-2 mb-2">
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium ${
                          adaptive.diagnosis.is_correct
                            ? "bg-success-light text-success border border-success/20"
                            : adaptive.diagnosis.is_partial
                            ? "bg-orange-light text-orange-deep border border-orange/20"
                            : "bg-orange-light text-orange-deep border border-orange/20"
                        }`}
                      >
                        {adaptive.diagnosis.is_correct ? "Correct" : adaptive.diagnosis.is_partial ? "Partially correct" : "Incorrect"}
                      </span>
                    </div>
                    <p className="text-sm text-ink leading-relaxed mb-2">{adaptive.diagnosis.explanation}</p>
                    <p className="text-xs text-muted">
                      {adaptive.diagnosis.recommended_action}
                    </p>
                  </div>
                )}

                {adaptive.adaptedExplanation && (
                  <div className="mt-3 rounded-lg border border-border bg-surface p-3">
                    <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-2">
                      Adapted explanation
                    </p>
                    <p className="text-sm text-ink leading-relaxed">{adaptive.adaptedExplanation}</p>
                  </div>
                )}

                {adaptive.phase !== "track" && (
                  <div className="mt-3 flex flex-col-reverse sm:flex-row sm:justify-end gap-2">
                    {adaptive.can_retry && (
                      <Button
                        type="button"
                        variant="secondary"
                        onClick={() => void loadAdaptiveQuestion()}
                        disabled={adaptive.loading}
                      >
                        Try another question
                      </Button>
                    )}
                    {adaptive.can_continue && (
                      <Button onClick={() => void completeAdaptiveSession()} disabled={adaptive.loading}>
                        Continue
                      </Button>
                    )}
                    {adaptive.can_exit && (
                      <Button type="button" variant="ghost" onClick={exitAdaptiveSession} disabled={adaptive.loading}>
                        Exit loop
                      </Button>
                    )}
                  </div>
                )}

                {adaptive.phase === "track" && (
                  <div className="mt-3 rounded-lg border border-border bg-surface p-3">
                    <p className="text-sm font-medium text-ink">Session complete.</p>
                    <p className="mt-1 text-xs text-muted">
                      Your learning evidence has been recorded. Mastery was updated through validated
                      assessment results only.
                    </p>
                    <Button onClick={exitAdaptiveSession}>Close</Button>
                  </div>
                )}
              </>
            )}

            {!adaptive.sessionId && (
              <div className="rounded-lg border border-border bg-surface p-4 text-center">
                <p className="text-sm text-muted">Start an adaptive learning session for this course.</p>
                <Button onClick={startAdaptiveSession} loading={adaptive.loading} disabled={adaptive.loading}>
                  Start adaptive session
                </Button>
              </div>
            )}
          </div>
        )}

        <ConversationComposer
          input={input}
          onInputChange={setInput}
          onSubmit={sendMessage}
          attachments={attachments}
          onAddAttachment={handleAddAttachment}
          onRemoveAttachment={handleRemoveAttachment}
          disabled={sending || uploading}
          sending={sending}
          onStop={handleStop}
          showModeSelector={false}
          textareaId="ai-companion-input"
        />

        <VoiceInteraction
          onTranscriptionComplete={(text) => {
            setInput(text);
            setMode("explain");
          }}
        />

        {renameOpen ? (
          <Dialog
            open
            onClose={() => setRenameOpen(false)}
            title="Rename conversation"
            description="Enter a new title for this conversation."
            size="sm"
          >
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void saveRename();
              }}
              className="space-y-3"
            >
              <Field id="rename-title" label="Conversation title" required>
                {({ id, "aria-describedby": describedBy, "aria-invalid": ariaInvalid, required }) => (
                  <input
                    id={id}
                    value={renameInput}
                    onChange={(e) => setRenameInput(e.target.value)}
                    className={inputClasses}
                    autoComplete="off"
                    aria-describedby={describedBy}
                    aria-invalid={ariaInvalid}
                    required={required}
                  />
                )}
              </Field>
              <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
                <Button type="button" variant="secondary" onClick={() => setRenameOpen(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={!renameInput.trim()}>
                  Rename
                </Button>
              </div>
            </form>
          </Dialog>
        ) : null}
        <AgentCommandPalette
          isOpen={commandPaletteOpen}
          onClose={() => setCommandPaletteOpen(false)}
          onAction={(action) => {
            // Map quick actions to agent actions
            const actionMap: Record<string, AgentAction> = {
              search_courses: { type: "search_courses", payload: {} },
              open_course_library: { type: "open_course_library", payload: {} },
              open_dashboard: { type: "open_dashboard", payload: {} },
              open_progress: { type: "get_learning_progress", payload: {} },
              open_assessments: { type: "open_assessments", payload: {} },
              open_notes: { type: "open_user_notes", payload: {} },
              open_settings: { type: "open_settings", payload: {} },
              open_sections: { type: "open_sections", payload: {} },
            };
            const agentAction = actionMap[action.id];
            if (agentAction) {
              executeAgentAction(agentAction);
            }
          }}
        />
      </div>
    </div>
  );
}
