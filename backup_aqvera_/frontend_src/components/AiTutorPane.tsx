"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { cn } from "@/lib/cn";
import {
  SendIcon,
  LoaderIcon,
  AlertIcon,
  CheckIcon,
  SparkIcon,
  MessageIcon,
} from "@/components/Icons";
import { Button } from "@/components/Button";
import { Field } from "@/components/Field";
import { Alert } from "@/components/Alert";
import { EmptyState } from "@/components/EmptyState";
import { Citation } from "@/components/Citation";
import { Math } from "@/components/Math";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { ChatMessage, ChatMessageSource, ConversationRead } from "@/lib/api";

interface AiTutorPaneProps {
  domainKey: string;
  domainLabel: string;
  topic?: string | null;
  courseId?: number | null;
  lessonId?: number | null;
  trackKey?: string | null;
  featureId?: string | null;
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
}

export function AiTutorPane({
  domainKey,
  domainLabel,
  topic,
  courseId,
  lessonId,
  open = true,
  onOpenChange,
}: AiTutorPaneProps) {
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();

  const [conversation, setConversation] = useState<ConversationRead | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [status, setStatus] = useState<{
    configured: boolean;
    provider: string | null;
    model: string | null;
    message: string;
  } | null>(null);
  const [error, setError] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    if (!isAuthenticated) return;
    void (async () => {
      try {
        const [convRes, statusRes] = await Promise.all([
          api.createConversation(`Tutor · ${domainLabel}`, courseId ?? null),
          api.getAiStatus().catch(() => null),
        ]);
        setConversation(convRes);
        if (statusRes) setStatus(statusRes);
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Could not start the AI tutor.",
        );
      }
    })();
  }, [api, domainLabel, courseId, isAuthenticated]);

  const sendQuestion = useCallback(async () => {
    if (!conversation || !input.trim() || sending) return;
    const question = input.trim();
    setInput("");
    const optimistic: ChatMessage = {
      id: `opt-${Date.now()}`,
      role: "user",
      content: question,
      conversation_id: conversation.id,
      sources: [],
      evidence_type: null,
      provider: null,
      model: null,
      status: "complete",
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimistic]);
    scrollToBottom();

    setSending(true);
    setError("");
    try {
      const reply = await api.tutorAsk(
        conversation.id,
        question,
        courseId ?? null,
        lessonId ?? null,
        "standard",
        trackKey ?? null,
        featureId ?? null,
      );
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimistic.id),
        reply,
      ]);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "The tutor could not respond.",
      );
      setMessages((prev) => [...prev.filter((m) => m.id !== optimistic.id)]);
    } finally {
      setSending(false);
      scrollToBottom();
    }
  }, [api, conversation, input, sending, courseId, lessonId, trackKey, featureId, scrollToBottom]);

  const renderMath = (part: string, i: number) => {
    const isMath = part.startsWith("$") && part.endsWith("$") && part.length > 2;
    return isMath ? (
      <Math key={i} expression={part.slice(1, -1)} inline />
    ) : (
      <span key={i}>{part}</span>
    );
  };

  if (isLoading) return null;

  if (!isAuthenticated) {
    return (
      <div className="rounded-xl border border-dashed border-border bg-surface p-6 text-center">
        <MessageIcon size={32} className="mb-3 text-muted" />
        <h3 className="font-editorial text-md font-semibold text-ink">Tutor unavailable</h3>
        <p className="mt-1 text-sm text-muted">Reload this page to reconnect to your private demo tutor.</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-orange-deep/40 bg-orange-light/50 p-5">
        <Alert tone="error" title="Tutor unavailable">{error}</Alert>
      </div>
    );
  }

  if (!status?.configured) {
    return (
      <div className="rounded-xl border border-dashed border-border bg-surface-secondary p-6 text-center">
        <AlertIcon size={24} className="mb-3 text-muted" />
        <h3 className="font-editorial text-md font-semibold text-ink">AI tutor not configured</h3>
        <p className="mt-1 text-sm text-muted">
          {status?.message || "No AI provider is configured. Configure a provider (OpenAI-compatible, Anthropic, etc.) to enable AI tutoring."}
        </p>
      </div>
    );
  }

  if (!conversation) return null;

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between border-b border-border pb-3">
        <div className="flex items-center gap-2">
          <SparkIcon size={16} className="text-baby-blue-deep" />
          <span className="font-semibold text-ink">AI Tutor · {domainLabel}</span>
        </div>
        {topic && (
          <span className="text-xs font-medium text-muted">{topic}</span>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4" ref={messagesEndRef}>
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <MessageIcon size={40} className="mb-3 text-muted/40" />
            <p className="text-sm text-muted">
              Ask the tutor about {topic ?? "this concept"}.
            </p>
            <p className="mt-1 text-xs text-muted">
              Example: “Explain this at my level” or “Why is this true?”
            </p>
          </div>
        ) : (
          messages.map((message) => (
            <div
              key={message.id}
              className={cn(
                "flex flex-col gap-2",
                message.role === "user" ? "items-end" : "items-start",
              )}
            >
              {message.role === "user" ? (
                <div className="max-w-[80%] rounded-lg bg-orange-fill text-white p-3 shadow-sm">
                  {message.content}
                </div>
              ) : (
                <>
                  <div className="max-w-[80%] rounded-lg border border-border bg-surface p-3 shadow-sm">
                    <div className="prose prose-sm text-sm leading-relaxed text-ink whitespace-pre-wrap break-words">
                      {message.content.split(/(?=\$.*?\$)/g).map(renderMath)}
                    </div>
                    {message.sources && message.sources.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        {message.sources.map((src, i) => (
                          <Citation
                            key={i}
                            title={src.document_title ?? "Source"}
                            source={src.source_key ?? undefined}
                            page={src.page ?? undefined}
                            section={src.section ?? undefined}
                            verified={
                              src.verification_status === "verified"
                            }
                          />
                        ))}
                      </div>
                    )}
                    <div className="mt-2 flex items-center gap-1 text-[11px] text-muted">
                      {message.provider && <span>{message.provider}</span>}
                      {message.provider && message.model && <span>·</span>}
                      {message.model && <span>{message.model}</span>}
                      {message.provider && message.evidence_type && <span>·</span>}
                      {message.evidence_type && <span>{message.evidence_type}</span>}
                    </div>
                  </div>
                  <div className="flex items-center gap-1 text-[11px] text-muted">
                    <span>Tutor</span>
                  </div>
                </>
              )}
            </div>
          ))
        )}
      </div>

      <div className="border-t border-border p-3 bg-surface">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void sendQuestion();
          }}
          className="flex gap-2"
        >
          <Field id="tutor-input" label="Ask the tutor">
            {({ id, ...inputProps }) => (
              <input
                id={id}
                {...inputProps}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask a question about this topic…"
                disabled={sending}
                className="flex-1"
              />
            )}
          </Field>
          <Button
            type="submit"
            variant="primary"
            size="sm"
            disabled={sending || !input.trim()}
            className="whitespace-nowrap"
          >
            {sending ? (
              <LoaderIcon size={16} className="animate-spin mr-2 motion-reduce:animate-none" />
            ) : (
              <SendIcon size={16} />
            )}
          </Button>
        </form>
      </div>
    </div>
  );
}
