"use client";

import * as React from "react";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useParams } from "next/navigation";
import { CloseIcon, SendIcon, SparkIcon, MessageIcon, BookIcon, ArrowLeftIcon, AlertIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { useAuth } from "@/components/AuthContext";
import { formatRelativeTime } from "@/lib/format";
import { cn } from "@/lib/cn";
import type { ChatMessage, Conversation } from "@/lib/types";

interface AiPanelProps {
  open: boolean;
  onClose: () => void;
  courseId?: number | null;
}

interface AIStatus {
  configured: boolean;
  provider: string | null;
  message: string | null;
}

export function AiPanel({ open, onClose, courseId }: AiPanelProps) {
  const { apiFetch, isAuthenticated, isLoading: authLoading } = useAuth();
  const router = useRouter();
  const params = useParams();
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [aiStatus, setAIStatus] = useState<AIStatus | null>(null);
  const [aiStatusLoading, setAIStatusLoading] = useState(true);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const loadAIStatus = useCallback(async () => {
    try {
      const res = await apiFetch("/api/conversations/ai-status");
      if (!res.ok) return;
      const data = (await res.json()) as AIStatus;
      setAIStatus(data);
    } catch {
      // status is informational
    } finally {
      setAIStatusLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    void loadAIStatus();
  }, [loadAIStatus]);

  const loadOrCreateConversation = useCallback(async () => {
    if (!courseId) return;
    try {
      setLoading(true);
      const res = await apiFetch(`/api/conversations?course_id=${courseId}&limit=1`);
      let data: Conversation[] = [];
      if (res.ok) {
        data = (await res.json()) as Conversation[];
      }
      if (data.length > 0) {
        setConversation(data[0]);
        void loadMessages(data[0].id);
      }
    } finally {
      setLoading(false);
    }
  }, [apiFetch, courseId]);

  const loadMessages = useCallback(async (id: number) => {
    try {
      const res = await apiFetch(`/api/conversations/${id}`);
      if (!res.ok) throw new Error("Could not load conversation.");
      const data = (await res.json()) as Conversation & { messages?: ChatMessage[] };
      setMessages(data.messages ?? []);
    } catch {
      setError("Could not load conversation history.");
    }
  }, [apiFetch]);

  useEffect(() => {
    if (!open) return;
    if (courseId) {
      void loadOrCreateConversation();
    } else {
      setConversation(null);
      setMessages([]);
    }
  }, [open, courseId, loadOrCreateConversation]);

  const scrollToBottom = useCallback(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, []);

  useEffect(() => {
    if (sending) {
      scrollToBottom();
    }
  }, [sending, scrollToBottom]);

  async function sendMessage() {
    const question = input.trim();
    if (!question || sending) return;

    setSending(true);
    setInput("");

    let activeConversation = conversation;

    try {
      if (!activeConversation) {
        const createRes = await apiFetch("/api/conversations", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title: question.length > 60 ? `${question.slice(0, 57)}…` : question,
            course_id: courseId ?? null,
          }),
        });
        if (!createRes.ok) throw new Error("Could not start a conversation.");
        activeConversation = (await createRes.json()) as Conversation;
        setConversation(activeConversation);
      }

      const userRes = await apiFetch(`/api/conversations/${activeConversation.id}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ role: "user", content: question }),
      });
      if (!userRes.ok) throw new Error("Your message could not be saved.");
      const userMessage = (await userRes.json()) as ChatMessage;
      setMessages((current) => [...current, userMessage]);

      if (!aiStatus?.configured) {
        setError(
          "No live AI provider is configured. Your message is saved, but an answer cannot be generated yet.",
        );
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
            current.map((m) => (m.id === assistantMessage.id ? { ...assistantMessage, id: saved.id } : m))
          );
        }
      } catch {
        // answer still visible in this session
      }
    } catch (sendError) {
      setError(sendError instanceof Error ? sendError.message : "Your message could not be sent.");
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

  if (!open) return null;

  const showWelcome = messages.length === 0;
  const isMobile = typeof window !== "undefined" && window.innerWidth < 768;

  return (
    <div className="fixed inset-0 z-[200] flex flex-col">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-ink/40 backdrop-blur-sm transition-opacity duration-300"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Panel */}
      <div
        ref={containerRef}
        className={cn(
          "absolute right-0 top-0 bottom-0 z-[201] w-full sm:w-[480px] flex flex-col border-l border-border bg-white shadow-2xl transition-transform duration-300 transform translate-x-full sm:translate-x-0",
          isMobile ? "bottom-0 h-full sm:bottom-auto" : "",
        )}
      >
        <div className="flex items-center justify-between border-b border-border bg-white/95 px-4 py-3 shrink-0">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-light text-blue-text">
              <SparkIcon size={16} />
            </div>
            <div>
              <p className="font-medium text-ink">AI study companion</p>
              <p className="text-xs text-muted">
                {aiStatusLoading ? "Checking provider…" : aiStatus?.configured ? "AI responses available" : "AI unavailable"}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="flex h-9 w-9 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface-secondary hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
            aria-label="Close companion"
          >
            <CloseIcon size={18} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 sm:p-6">
          {error ? (
            <div className="mb-4 rounded-lg border border-orange-deep/40 bg-orange-light/60 p-3 text-sm">
              <p className="font-semibold text-ink">{error}</p>
              {courseId ? (
                <button
                  type="button"
                  onClick={() => void loadOrCreateConversation()}
                  className="mt-2 font-semibold underline underline-offset-4 hover:text-ink"
                >
                  Try again
                </button>
              ) : null}
            </div>
          ) : null}

          <div className="flex flex-col gap-4">
            {showWelcome ? (
              <div className="rounded-lg border border-border bg-white p-4 sm:p-6">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-white/25 text-ink">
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
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${isUser ? "bg-blue text-white" : "bg-surface-secondary text-ink"}`}
                    aria-hidden="true"
                  >
                    {isUser ? <MessageIcon size={16} /> : <SparkIcon size={16} />}
                  </span>
                  <div className={`min-w-0 max-w-[85%] ${isUser ? "items-end" : "items-start"}`}>
                    <div
                      className={`rounded-xl border px-4 py-3 text-sm leading-relaxed ${isUser ? "rounded-tr-none border-blue bg-blue text-white" : "rounded-tl-none border-border bg-white text-ink"}`}
                    >
                      <p className="whitespace-pre-wrap break-words">{message.content}</p>
                    </div>
                    <div className={`mt-1.5 flex items-center gap-2 px-1 text-[11px] text-muted ${isUser ? "justify-end" : "justify-start"}`}>
                      <span>{isUser ? "You" : "AQVERA AI"}</span>
                      {message.evidence_type && !isUser ? (
                        <span className="rounded border border-orange/20 px-1.5 py-0.5 text-[10px] font-medium text-orange-deep">
                          {message.evidence_type}
                        </span>
                      ) : null}
                    </div>
                  </div>
                </article>
              );
            })}

            {sending ? (
              <div className="flex gap-3">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-surface-secondary text-ink">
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

        <form onSubmit={(e) => { e.preventDefault(); void sendMessage(); }} className="shrink-0 border-t border-border bg-white p-4 sm:p-6">
          <div className="flex items-end gap-2 rounded-xl border border-border bg-white p-2 focus-within:border-blue focus-within:ring-2 focus-within:ring-blue/30">
            <label htmlFor="ai-companion-input" className="sr-only">
              Message to AI companion
            </label>
            <textarea
              id="ai-companion-input"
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
            {aiStatus?.configured ? " Answers are generated with academic context; review them for accuracy." : null}
          </p>
        </form>
      </div>
    </div>
  );
}
