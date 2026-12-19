"use client";

import type { ChatMessage } from "@/lib/types";
import { RichMessage } from "@/components/RichMessage";
import { Badge } from "@/components/Badge";
import { CopyIcon, RefreshCwIcon, StopIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { cn } from "@/lib/cn";

interface MessageBubbleProps {
  message: ChatMessage;
  isSample?: boolean;
}

const STATUS_LABEL: Record<string, string> = {
  sending: "Sending…",
  sending_error: "Send error",
  stopped: "Stopped",
  complete: "Delivered",
};

function messageTime(message: ChatMessage): string {
  if (!message.created_at) return "";
  try {
    return new Date(message.created_at).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

export function MessageBubble({ message, isSample = false }: MessageBubbleProps) {
  const isUser = message.role === "user";
  const isComplete = message.status === "complete" || !message.status;
  const time = messageTime(message);

  return (
    <div
      className={cn(
        "flex gap-3 px-5 py-4 sm:px-6",
        isUser ? "flex-row-reverse" : "",
        isSample ? "opacity-90" : "",
      )}
    >
      {!isUser ? (
        <div className="shrink-0 mt-1">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-light text-blue-deep text-xs font-semibold">
            A
          </div>
        </div>
      ) : null}

      <div className="min-w-0 flex-1">
        <div
          className={cn(
            "rounded-2xl px-4 py-3 leading-relaxed break-words shadow-sm border",
            isUser
              ? "bg-blue-fill text-white border-transparent"
              : "bg-surface text-ink border-border",
          )}
        >
          <RichMessage content={message.content} />
          {isComplete && time ? (
            <p className="mt-2 text-[11px] text-muted">
              {isUser ? "You" : "AI Tutor"} · {time}
            </p>
          ) : null}
          {!isComplete ? (
            <div className="mt-2 flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-blue-fill animate-pulse" aria-hidden="true" />
              <span className="text-[11px] font-medium text-blue-deep">
                {STATUS_LABEL[message.status ?? "sending"] ?? "Sending…"}
              </span>
            </div>
          ) : null}
          {isSample ? (
            <p className="mt-2.5 flex items-center gap-1 text-[10px] uppercase tracking-wider text-muted/70">
              <span className="w-2 h-2 rounded-full bg-muted" aria-hidden="true" />
              Sample preview · illustrative only
            </p>
          ) : null}
        </div>

        {!isUser && isComplete ? (
          <div className="mt-2.5 flex items-center gap-2 text-[11px]">
            <Button variant="ghost" size="icon" onClick={() => {}} aria-label="Copy response" className="h-7 w-7 shrink-0 text-muted hover:bg-surface hover:text-ink">
              <CopyIcon size={14} />
            </Button>
            <Button variant="ghost" size="icon" onClick={() => {}} aria-label="Regenerate" className="h-7 w-7 shrink-0 text-muted hover:bg-surface hover:text-ink">
              <RefreshCwIcon size={14} />
            </Button>
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-border text-muted">
              <Badge tone="neutral">Complete</Badge>
            </span>
          </div>
        ) : null}

        {!isUser && !isComplete ? (
          <Button
            variant="ghost"
            size="icon"
            onClick={() => {}}
            aria-label="Stop generation"
            className="h-7 w-7 shrink-0 text-muted hover:bg-surface hover:text-orange-deep"
          >
            <StopIcon size={14} className="text-orange-deep" />
          </Button>
        ) : null}
      </div>

      {isUser ? (
        <div className="shrink-0 mt-1">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-surface-secondary text-ink text-xs font-semibold">
            U
          </div>
        </div>
      ) : null}
    </div>
  );
}
