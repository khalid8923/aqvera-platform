"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer } from "@/components/PageHeader";
import { Alert } from "@/components/Alert";
import { Button, LinkButton } from "@/components/Button";
import { Skeleton } from "@/components/Skeleton";
import { StartConversationButton } from "@/components/StartConversationButton";
import { useAuth } from "@/components/AuthContext";
import { formatDateTime } from "@/lib/format";
import type { ChatMessage, Conversation, Attachment } from "@/lib/types";
import {
  AlertIcon,
  ArrowLeftIcon,
  BookIcon,
  CalculatorIcon,
  EditIcon,
  MessageIcon,
  SparkIcon,
  TrashIcon,
} from "@/components/Icons";
import { ChatMessage as ChatBubble } from "@/components/ChatMessage";
import { ConversationComposer } from "@/components/ConversationComposer";
import { Dialog } from "@/components/Dialog";
import { Field, inputClasses } from "@/components/Field";
import { ToolLauncher, ToolResultsPanel } from "@/components/ToolLauncher";

interface AIStatus {
  configured: boolean;
  provider: string | null;
  message: string | null;
}

const SUGGESTIONS = [
  "Explain a concept from my course",
  "Work through a practice problem with me",
  "Help me review for an assessment",
];

export default function ChatPage() {
  const params = useParams();
  const router = useRouter();
  const { apiFetch, isAuthenticated, isLoading: authLoading } = useAuth();
  const rawId = typeof params.id === "string" ? params.id : "";
  const conversationId = /^\d+$/.test(rawId) ? Number(rawId) : null;
  const isDraft = conversationId === null;

  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(conversationId !== null);
  const [error, setError] = useState("");
  const [aiStatus, setAIStatus] = useState<AIStatus | null>(null);
  const [aiStatusLoading, setAIStatusLoading] = useState(true);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [notice, setNotice] = useState("");
  const [courseTitle, setCourseTitle] = useState("");
  const [attachments, setAttachments] = useState<Attachment[]>([]);
  const [uploading, setUploading] = useState(false);
  const [stopGeneration, setStopGeneration] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [renameOpen, setRenameOpen] = useState(false);
  const [renameInput, setRenameInput] = useState("");
  const [toolsOpen, setToolsOpen] = useState(false);
  const [toolRefreshKey, setToolRefreshKey] = useState(0);
  const bottomRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const loadConversation = useCallback(async () => {
    if (conversationId === null) return;
    try {
      const res = await apiFetch(`/api/conversations/${conversationId}`);
      if (!res.ok) {
        throw new Error(
          res.status === 404
            ? "This conversation could not be found. It may have been deleted."
            : "We could not load this conversation."
        );
      }
      const data = (await res.json()) as Conversation & { messages?: ChatMessage[] };
      setConversation(data);
      setMessages((data.messages ?? []).map((m) => ({ ...m, status: "complete" as const })));
      setError("");
    } catch (loadError) {
      setError(
        loadError instanceof Error ? loadError.message : "We could not load this conversation."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch, conversationId]);

  useEffect(() => {
    if (conversationId === null) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch(`/api/conversations/${conversationId}`);
        if (!res.ok) {
          throw new Error(
            res.status === 404
              ? "This conversation could not be found. It may have been deleted."
              : "We could not load this conversation."
          );
        }
        const data = (await res.json()) as Conversation & { messages?: ChatMessage[] };
        if (!cancelled) {
          setConversation(data);
          setMessages((data.messages ?? []).map((m) => ({ ...m, status: "complete" as const })));
          setError("");
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error ? loadError.message : "We could not load this conversation."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, conversationId]);

  function retryLoad() {
    setLoading(true);
    void loadConversation();
  }

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch("/api/conversations/ai-status");
        if (!res.ok) return;
        const data = (await res.json()) as AIStatus;
        if (!cancelled) setAIStatus(data);
      } catch {
        // The status banner is informational; the composer handles failures.
      } finally {
        if (!cancelled) setAIStatusLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch]);

  useEffect(() => {
    if (!conversation?.course_id) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch(`/api/courses/${conversation.course_id}`);
        if (!res.ok) return;
        const course = (await res.json()) as { title: string };
        if (!cancelled) setCourseTitle(course.title);
      } catch {
        // Course context is optional.
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, conversation?.course_id]);

  useEffect(() => {
    const reduceMotion =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    bottomRef.current?.scrollIntoView({
      behavior: reduceMotion ? "auto" : "smooth",
      block: "end",
    });
  }, [messages, sending]);

  const MAX_FILE_SIZE = 10 * 1024 * 1024;

  async function handleAddAttachment(file: File) {
    if (file.size > MAX_FILE_SIZE) {
      setNotice("File is too large. Maximum size is 10 MB.");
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
      if (conversation?.course_id) {
        formData.append("course_id", String(conversation.course_id));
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
      setNotice(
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
      setNotice("Wait for the attachment upload to finish before sending.");
      return;
    }
    if (attachments.some((a) => a.status === "failed")) {
      setNotice("Remove the failed attachment or add it again before sending.");
      return;
    }

    setSending(true);
    setStopGeneration(false);
    setNotice("");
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
            course_id: null,
          }),
          signal: controller.signal,
        });
        if (!createRes.ok) throw new Error("We could not start a new conversation. Please try again.");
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
        if (!userRes.ok) throw new Error("Your message could not be saved. Please try again.");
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
        setNotice(
          "Your message was saved to this conversation. No live AI provider is configured, so an answer cannot be generated yet."
        );
        if (isDraft) {
          router.replace(`/chat/${activeConversation.id}`);
        }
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
          lesson_id: null,
          mode: "explain",
          material_ids: materialIds,
        }),
        signal: controller.signal,
      });
      if (!aiRes.ok) throw new Error("The AI tutor could not answer. Your message was saved.");
      const aiData = (await aiRes.json()) as ChatMessage;
      if (controller.signal.aborted) return;

      setMessages((current) => [...current, { ...aiData, status: "complete" }]);

      if (isDraft) {
        router.replace(`/chat/${activeConversation.id}`);
      }
    } catch (sendError) {
      if (sendError instanceof DOMException && sendError.name === "AbortError") {
        return;
      }
      setNotice(
        sendError instanceof Error ? sendError.message : "Your message could not be sent."
      );
      if (!persisted) {
        setMessages((current) =>
          current.map((m) =>
            m.id === activeMessageId ? { ...m, status: "sending_error" } : m
          )
        );
        setInput(question);
      } else if (isDraft && activeConversation) {
        router.replace(`/chat/${activeConversation.id}`);
      }
    } finally {
      if (abortRef.current === controller) abortRef.current = null;
      setSending(false);
      setStopGeneration(false);
    }
  }

  function handleStop() {
    if (!sending) return;
    abortRef.current?.abort();
    abortRef.current = null;
    setStopGeneration(true);
    setSending(false);
    setNotice("Generation stopped. Any saved message remains in the conversation.");
  }

  async function handleRegenerate(message: ChatMessage) {
    if (!conversation || sending || typeof message.id !== "number") return;
    setSending(true);
    setStopGeneration(false);
    setNotice("");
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
          lesson_id: null,
          mode: "explain",
        }),
        signal: controller.signal,
      });
      if (!aiRes.ok) throw new Error("Could not regenerate response.");
      const aiData = (await aiRes.json()) as ChatMessage;
      if (controller.signal.aborted) return;
      setMessages((current) => {
        const target = current.findIndex((m) => m.id === message.id);
        if (target === -1) return current;
        return [...current.slice(0, target), { ...aiData, status: "complete" }];
      });
    } catch (regenError) {
      if (regenError instanceof DOMException && regenError.name === "AbortError") return;
      setNotice(regenError instanceof Error ? regenError.message : "Could not regenerate response.");
    } finally {
      if (abortRef.current === controller) abortRef.current = null;
      setSending(false);
    }
  }

  function handleEdit(message: ChatMessage) {
    if (typeof message.id !== "number") return;
    setInput(message.content);
    setEditingId(message.id);
    setNotice("");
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
      setNotice("Could not rename conversation.");
    }
  }

  async function handleDelete() {
    if (!conversation) return;
    try {
      const res = await apiFetch(`/api/conversations/${conversation.id}`, {
        method: "DELETE",
      });
      if (!res.ok) throw new Error("Could not delete conversation.");
      setConversation(null);
      setMessages([]);
      setNotice("");
      router.push("/dashboard");
    } catch {
      setNotice("Could not delete conversation.");
    }
  }

  if (authLoading) {
    return (
      <Shell padded={false}>
        <div className="flex h-[calc(100dvh-4rem)] items-center justify-center">
          <p className="text-sm text-muted">Loading conversation…</p>
        </div>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <div className="flex flex-col items-center rounded-xl border border-border bg-surface px-6 py-16 text-center">
            <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-surface text-ink">
              <MessageIcon size={22} />
            </div>
            <h1 className="font-editorial text-2xl font-semibold text-ink">Your demo workspace could not reconnect</h1>
            <p className="mt-3 max-w-sm text-sm leading-relaxed text-muted">
              Reload this page to reconnect to your private demo conversations and continue
              where you left off.
            </p>
            <div className="mt-7 flex flex-wrap justify-center gap-3">
              <LinkButton href="/discover">Browse fields</LinkButton>
              <LinkButton href="/dashboard" variant="secondary">
                Back to dashboard
              </LinkButton>
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (loading) {
    return (
      <Shell padded={false}>
        <div className="flex h-[calc(100dvh-4rem)] flex-col">
          <div className="border-b border-border bg-surface px-4 py-4 sm:px-6">
            <Skeleton className="h-5 w-48" />
            <Skeleton className="mt-2 h-3 w-32" />
          </div>
          <div className="flex-1 space-y-5 overflow-hidden p-4 sm:p-6">
            <Skeleton className="h-20 w-3/4" />
            <Skeleton className="ml-auto h-16 w-2/3" />
            <Skeleton className="h-24 w-4/5" />
          </div>
        </div>
      </Shell>
    );
  }

  if (error) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <Alert tone="error" title="Conversation unavailable">
            <p>{error}</p>
            <div className="mt-4 flex flex-wrap gap-3">
              <Button variant="secondary" onClick={retryLoad}>
                Try again
              </Button>
              <LinkButton href="/dashboard" variant="secondary">
                Back to dashboard
              </LinkButton>
            </div>
          </Alert>
        </PageContainer>
      </Shell>
    );
  }

  const showWelcome = messages.length === 0;
  const title = conversation?.title ?? "New conversation";
  const canManage = Boolean(conversation);

  return (
    <Shell padded={false}>
      <div className="flex h-[calc(100dvh-4rem)] flex-col bg-background">
        <header className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-border bg-surface px-4 py-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <Link
              href="/dashboard"
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
              aria-label="Back to dashboard"
            >
              <ArrowLeftIcon size={18} />
            </Link>
            <div className="min-w-0">
              <h1 className="truncate font-editorial text-lg font-semibold text-ink">{title}</h1>
              <p className="flex items-center gap-1.5 text-xs text-muted">
                {conversation?.course_id ? (
                  <>
                    <BookIcon size={13} />
                    <span className="truncate">{courseTitle || `Course #${conversation.course_id}`}</span>
                  </>
                ) : (
                  "General study conversation"
                )}
                {conversation?.updated_at ? (
                  <span className="hidden sm:inline">· {formatDateTime(conversation.updated_at)}</span>
                ) : null}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setToolsOpen(true)}
              className="inline-flex h-9 items-center gap-1.5 rounded-md border border-border px-2.5 text-sm font-medium text-ink transition-colors hover:bg-surface-secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
              aria-label="Open academic tools"
            >
              <CalculatorIcon size={16} />
              <span className="hidden sm:inline">Tools</span>
            </button>
            {canManage ? (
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
            <StartConversationButton
              label="New conversation"
              variant="secondary"
              size="sm"
              onError={setNotice}
            />
          </div>
        </header>

        {!aiStatusLoading && aiStatus && !aiStatus.configured ? (
          <div className="shrink-0 border-b border-orange-deep/30 bg-orange-light/20 px-4 py-2.5 sm:px-6">
            <div className="mx-auto flex max-w-3xl items-start gap-2.5 text-xs leading-relaxed text-ink">
              <AlertIcon size={15} className="mt-0.5 shrink-0" />
              <p>
                <span className="font-semibold">AI responses are unavailable.</span> No live AI
                provider is configured for this environment. Your messages are saved, but assistant
                answers cannot be generated yet.
              </p>
            </div>
          </div>
        ) : null}

        {notice ? (
          <div className="shrink-0 px-4 pt-3 sm:px-6">
            <div className="mx-auto max-w-3xl">
              <Alert tone="info">{notice}</Alert>
            </div>
          </div>
        ) : null}

        <div
          role="log"
          aria-label="Conversation messages"
          aria-live="polite"
          className="flex-1 overflow-y-auto px-4 py-6 sm:px-6"
        >
          <div className="mx-auto flex max-w-3xl flex-col gap-5">
            {showWelcome ? (
              <div className="rounded-xl border border-border bg-surface p-6 sm:p-8">
                <div className="flex items-center gap-3">
                  <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-surface-secondary text-ink">
                    <SparkIcon size={22} />
                  </span>
                  <div>
                    <h2 className="font-editorial text-2xl font-semibold text-ink">
                      AQVERA AI learning companion
                    </h2>
                    <p className="text-sm text-muted">Source-grounded study support</p>
                  </div>
                </div>
                <p className="mt-4 max-w-xl text-sm leading-relaxed text-muted">
                  Ask about a concept, work through a problem, or review a topic. When an AI
                  provider is configured, answers are generated from your course materials and
                  labelled with their evidence type.
                </p>
                <div className="mt-5 flex flex-wrap gap-2">
                  {SUGGESTIONS.map((suggestion) => (
                    <button
                      key={suggestion}
                      type="button"
                      onClick={() => setInput(suggestion)}
                      className="rounded-md border border-border px-3 py-2 text-left text-xs text-muted transition-colors hover:border-border/40 hover:bg-surface-secondary hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
                    >
                      {suggestion}
                    </button>
                  ))}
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
                  <span className="flex items-center gap-2 text-xs text-muted">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-orange-fill motion-reduce:animate-none" />
                    {stopGeneration ? "Stopping…" : aiStatus?.configured ? "Thinking…" : "Saving message…"}
                  </span>
                  {stopGeneration ? (
                    <Button variant="ghost" size="sm" onClick={handleStop} disabled={!sending}>
                      Stop
                    </Button>
                  ) : null}
                </div>
              </div>
            ) : null}

            <div ref={bottomRef} />
          </div>
        </div>

        {conversation ? (
          <div className="shrink-0 px-4 sm:px-6">
            <div className="mx-auto max-w-3xl py-2">
              <ToolResultsPanel
                conversationId={conversation.id}
                refreshKey={toolRefreshKey}
              />
            </div>
          </div>
        ) : null}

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
        />

        <ToolLauncher
          open={toolsOpen}
          onClose={() => setToolsOpen(false)}
          conversationId={conversation?.id ?? null}
          onExecuted={() => setToolRefreshKey((current) => current + 1)}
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
      </div>
    </Shell>
  );
}
