"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer } from "@/components/PageHeader";
import { Alert } from "@/components/Alert";
import { Badge } from "@/components/Badge";
import { Button, LinkButton } from "@/components/Button";
import { Skeleton } from "@/components/Skeleton";
import { StartConversationButton } from "@/components/StartConversationButton";
import { useAuth } from "@/components/AuthContext";
import { formatRelativeTime } from "@/lib/format";
import type { ChatMessage, Conversation } from "@/lib/types";
import {
  AlertIcon,
  ArrowLeftIcon,
  BookIcon,
  MessageIcon,
  SendIcon,
  SparkIcon,
  UserIcon,
} from "@/components/Icons";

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
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadConversation = useCallback(async () => {
    if (conversationId === null) {
      return;
    }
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
      setMessages(data.messages ?? []);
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
          setMessages(data.messages ?? []);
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

  async function handleSend(event: React.FormEvent) {
    event.preventDefault();
    await sendMessage();
  }

  async function sendMessage() {
    const question = input.trim();
    if (!question || sending) return;

    setSending(true);
    setNotice("");
    setInput("");

    let activeConversation = conversation;

    try {
      if (!activeConversation) {
        const createRes = await apiFetch("/api/conversations", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title: question.length > 60 ? `${question.slice(0, 57)}…` : question,
            course_id: null,
          }),
        });
        if (!createRes.ok) throw new Error("We could not start a new conversation. Please try again.");
        activeConversation = (await createRes.json()) as Conversation;
        setConversation(activeConversation);
      }

      const userRes = await apiFetch(`/api/conversations/${activeConversation.id}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ role: "user", content: question }),
      });
      if (!userRes.ok) throw new Error("Your message could not be saved. Please try again.");
      const userMessage = (await userRes.json()) as ChatMessage;
      setMessages((current) => [...current, userMessage]);

      if (!aiStatus?.configured) {
        setNotice(
          "Your message was saved to this conversation. No live AI provider is configured, so an answer cannot be generated yet."
        );
        if (isDraft) {
          router.replace(`/chat/${activeConversation.id}`);
        }
        return;
      }

      const aiRes = await apiFetch("/ai/tutor/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          conversation_id: activeConversation.id,
          question,
          course_id: activeConversation.course_id,
          lesson_id: null,
        }),
      });
      if (!aiRes.ok) throw new Error("The AI tutor could not answer. Your message was saved.");
      const aiData = (await aiRes.json()) as {
        answer: string;
        sources?: ChatMessage["sources"];
        evidence_type?: string;
      };

      const assistantMessage: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: "assistant",
        content: aiData.answer,
        conversation_id: activeConversation.id,
        sources: aiData.sources,
        evidence_type: aiData.evidence_type,
      };
      setMessages((current) => [...current, assistantMessage]);

      try {
        const saveRes = await apiFetch(
          `/api/conversations/${activeConversation.id}/messages`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ role: "assistant", content: aiData.answer }),
          }
        );
        if (saveRes.ok) {
          const saved = (await saveRes.json()) as ChatMessage;
          setMessages((current) =>
            current.map((message) =>
              message.id === assistantMessage.id ? { ...assistantMessage, id: saved.id } : message
            )
          );
        }
      } catch {
        // The answer is still visible in this session.
      }

      if (isDraft) {
        router.replace(`/chat/${activeConversation.id}`);
      }
    } catch (sendError) {
      setNotice(
        sendError instanceof Error ? sendError.message : "Your message could not be sent."
      );
      if (!activeConversation) setInput(question);
    } finally {
      setSending(false);
    }
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void sendMessage();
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
          <div className="flex flex-col items-center rounded-xl border border-border bg-white px-6 py-16 text-center">
            <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-white text-ink">
              <MessageIcon size={22} />
            </div>
            <h1 className="font-editorial text-2xl font-semibold text-ink">Sign in to chat</h1>
            <p className="mt-3 max-w-sm text-sm leading-relaxed text-muted">
              Conversations are private. Sign in to ask questions about your courses and review
              previous discussions.
            </p>
            <div className="mt-7 flex flex-wrap justify-center gap-3">
              <LinkButton href="/login">Sign in</LinkButton>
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
          <div className="border-b border-border bg-white px-4 py-4 sm:px-6">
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

  return (
    <Shell padded={false}>
      <div className="flex h-[calc(100dvh-4rem)] flex-col bg-background">
        <header className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-border bg-white px-4 py-3 sm:px-6">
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
                  <span className="hidden sm:inline">· {formatRelativeTime(conversation.updated_at)}</span>
                ) : null}
              </p>
            </div>
          </div>
          <StartConversationButton
            label="New conversation"
            variant="secondary"
            size="sm"
            onError={setNotice}
          />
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
              <div className="rounded-xl border border-border bg-white p-6 sm:p-8">
                <div className="flex items-center gap-3">
                  <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-white/25 text-ink">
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
                      className="rounded-md border border-border px-3 py-2 text-left text-xs text-muted transition-colors hover:border-border/40 hover:bg-white hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              </div>
            ) : null}

            {messages.map((message) => {
              const isUser = message.role === "user";
              return (
                <article
                  key={message.id}
                  className={`flex gap-3 ${isUser ? "flex-row-reverse" : "flex-row"}`}
                >
                  <span
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
                      isUser ? "bg-surface text-ink" : "bg-white/25 text-ink"
                    }`}
                    aria-hidden="true"
                  >
                    {isUser ? <UserIcon size={16} /> : <SparkIcon size={16} />}
                  </span>
                  <div className={`min-w-0 max-w-[85%] ${isUser ? "items-end" : "items-start"}`}>
                    <div
                      className={`rounded-xl border px-4 py-3 text-sm leading-relaxed ${
                        isUser
                          ? "rounded-tr-none border-ink bg-ink text-white"
                          : "rounded-tl-none border-border bg-white text-ink"
                      }`}
                    >
                      <p className="whitespace-pre-wrap break-words">{message.content}</p>
                    </div>
                    <div
                      className={`mt-1.5 flex flex-wrap items-center gap-2 px-1 text-[11px] text-muted ${
                        isUser ? "justify-end" : "justify-start"
                      }`}
                    >
                      <span>{isUser ? "You" : "AQVERA AI"}</span>
                      {message.evidence_type && !isUser ? (
                        <Badge tone="outline" className="capitalize">
                          {message.evidence_type}
                        </Badge>
                      ) : null}
                    </div>
                    {!isUser && message.sources && message.sources.length > 0 ? (
                      <div className="mt-2 rounded-lg border border-border bg-surface/70 px-3 py-2">
                        <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">
                          Sources
                        </p>
                        <ul className="mt-1 space-y-1 text-xs text-ink">
                          {message.sources.map((source, index) => (
                            <li key={`${source.document_title}-${index}`} className="break-words">
                              {source.document_title}
                              {source.section ? ` · ${source.section}` : ""}
                              {source.page ? ` · p. ${source.page}` : ""}
                              {source.slide ? ` · slide ${source.slide}` : ""}
                            </li>
                          ))}
                        </ul>
                      </div>
                    ) : null}
                  </div>
                </article>
              );
            })}

            {sending ? (
              <div className="flex gap-3">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-white/25 text-ink">
                  <SparkIcon size={16} />
                </span>
                <div className="rounded-xl rounded-tl-none border border-border bg-white px-4 py-3">
                  <span className="flex items-center gap-2 text-xs text-muted">
                     <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-blue-deep motion-reduce:animate-none" />
                    {aiStatus?.configured ? "Thinking…" : "Saving message…"}
                  </span>
                </div>
              </div>
            ) : null}

            <div ref={bottomRef} />
          </div>
        </div>

        <form
          onSubmit={handleSend}
          className="shrink-0 border-t border-border bg-white px-4 py-3 sm:px-6 sm:py-4"
        >
          <div className="mx-auto max-w-3xl">
            <label htmlFor="chat-input" className="sr-only">
              Message to AQVERA
            </label>
             <div className="flex items-end gap-2 rounded-xl border border-border bg-white p-2 focus-within:border-blue focus-within:ring-2 focus-within:ring-blue/30">
              <textarea
                id="chat-input"
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask anything about your courses…"
                rows={1}
                className="max-h-40 min-h-10 flex-1 resize-y border-0 bg-transparent px-2 py-2 text-sm leading-6 text-ink placeholder:text-muted focus:outline-none"
              />
              <Button type="submit" disabled={!input.trim() || sending} loading={sending}>
                {!sending ? <SendIcon size={16} /> : null}
                Send
              </Button>
            </div>
            <p className="mt-2 text-center text-[11px] leading-relaxed text-muted">
              Enter sends · Shift+Enter adds a line.
              {aiStatus?.configured
                ? " Answers are generated with academic context; review them for accuracy."
                : null}
            </p>
          </div>
        </form>
      </div>
    </Shell>
  );
}
