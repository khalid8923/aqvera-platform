"use client";

import { useCallback, useState } from "react";
import { CopyIcon, RefreshCwIcon, EditIcon, MessageIcon, SparkIcon } from "@/components/Icons";
import { RichMessage } from "@/components/RichMessage";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { EvidencePanel } from "@/components/EvidencePanel";
import { cn } from "@/lib/cn";
import { formatDateTime } from "@/lib/format";
import type { ChatMessage } from "@/lib/types";

interface ChatMessageProps {
  message: ChatMessage;
  isUser?: boolean;
  onCopy?: (text: string) => void;
  onRegenerate?: (message: ChatMessage) => void;
  onEdit?: (message: ChatMessage) => void;
  className?: string;
}

export function ChatMessage({
  message,
  isUser = false,
  onCopy,
  onRegenerate,
  onEdit,
  className,
}: ChatMessageProps) {
  const [copied, setCopied] = useState(false);
  const [activeEvidenceId, setActiveEvidenceId] = useState<number | null>(null);
  const status = message.status ?? (isUser ? "complete" : "complete");

  const handleCopy = useCallback(() => {
    const text = message.attachments?.length
      ? `${message.content}\n${message.attachments.map((a) => a.original_filename).join(", ")}`
      : message.content;
    navigator.clipboard.writeText(text);
    onCopy?.(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }, [message, onCopy]);

  const avatar = isUser ? (
    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-surface text-ink" aria-hidden="true">
      <MessageIcon size={16} />
    </span>
  ) : (
    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-surface-secondary text-ink" aria-hidden="true">
      <SparkIcon size={16} />
    </span>
  );

  const bubbleClass = cn(
    "rounded-xl border px-4 py-3 text-sm leading-relaxed min-w-0",
    isUser
      ? "rounded-tr-none border-ink bg-ink text-background"
      : "rounded-tl-none border-border bg-surface text-ink"
  );

  const metaClass = cn(
    "mt-1.5 flex flex-wrap items-center gap-2 px-1 text-[11px] text-muted",
    isUser ? "justify-end" : "justify-start"
  );

  const actionButtons = (
    <div className="flex items-center gap-1.5">
      <Button
        variant="ghost"
        size="icon"
        onClick={handleCopy}
        disabled={copied}
        aria-label={copied ? "Copied" : "Copy message"}
      >
        {copied ? <span className="text-xs font-medium text-ink">Copied</span> : <CopyIcon size={14} />}
      </Button>
      {!isUser && onRegenerate ? (
        <Button
          variant="ghost"
          size="icon"
          onClick={() => onRegenerate(message)}
          aria-label="Regenerate response"
        >
          <RefreshCwIcon size={14} />
        </Button>
      ) : null}
      {isUser && onEdit ? (
        <Button
          variant="ghost"
          size="icon"
          onClick={() => onEdit(message)}
          aria-label="Edit message"
        >
          <EditIcon size={14} />
        </Button>
      ) : null}
    </div>
  );

  return (
    <article
      key={message.id}
      className={cn("flex gap-3", isUser ? "flex-row-reverse" : "flex-row", className)}
    >
      {avatar}
      <div className={`min-w-0 max-w-[85%] ${isUser ? "items-end" : "items-start"}`}>
        <div className={bubbleClass}>
          {status === "sending" ? (
            <div className="flex items-center gap-2 text-xs text-muted animate-pulse">
              <span className="h-3 w-3 rounded-full bg-current"></span>
              Sending…
            </div>
          ) : message.content.trim() ? (
            <RichMessage content={message.content} />
          ) : (
            <span className={cn("text-xs", isUser ? "text-background/80" : "text-muted")}>
              Attachment only
            </span>
          )}
        </div>

        <div className={metaClass}>
          <span>{isUser ? "You" : "AQVERA AI"}</span>
          {message.created_at && (
            <span className="hidden sm:inline">
              · {formatDateTime(message.created_at)}
            </span>
          )}
          {!isUser && message.evidence_type ? (
            <Badge tone="outline" className="capitalize">
              {message.evidence_type}
            </Badge>
          ) : null}
          {message.status === "stopped" ? (
            <span className="rounded border border-orange/20 px-1.5 py-0.5 text-[10px] font-medium text-orange-deep">
              Stopped
            </span>
          ) : null}
          {message.status === "sending_error" ? (
            <span className="text-[10px] font-medium text-orange-deep">Not sent</span>
          ) : null}
          {!isUser && message.provider ? (
            <span className="text-[10px] font-medium">{message.provider}</span>
          ) : null}
          {actionButtons}
        </div>

        {!isUser && message.sources && message.sources.length > 0 ? (
          <div className="mt-2 rounded-lg border border-border bg-surface/70 px-3 py-2">
            <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">
              Evidence
            </p>
            <ul className="mt-1 space-y-1 text-xs text-ink">
              {message.sources.map((source, idx) => {
                const label = (
                  <>
                    {source.citation_id ? (
                      <span className="mr-1.5 font-medium text-blue">
                        [{source.citation_id}]
                      </span>
                    ) : null}
                    <span className="font-medium">{source.document_title}</span>
                    {source.section ? ` · ${source.section}` : ""}
                    {source.page ? ` · p. ${source.page}` : ""}
                    {source.slide ? ` · slide ${source.slide}` : ""}
                  </>
                );
                const key = `${source.source_key ?? source.document_title}-${source.evidence_id ?? idx}`;
                if (source.evidence_id) {
                  return (
                    <li key={key}>
                      <button
                        type="button"
                        onClick={() => setActiveEvidenceId(source.evidence_id ?? null)}
                        aria-label={`Open source evidence for ${source.document_title}${
                          source.page ? ` page ${source.page}` : ""
                        }`}
                        className="w-full rounded-sm px-1 py-0.5 text-left break-words transition-colors hover:bg-surface-secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
                      >
                        {label}
                        <span className="ml-1 text-[10px] font-medium text-blue underline underline-offset-2">
                          View excerpt
                        </span>
                      </button>
                    </li>
                  );
                }
                return (
                  <li key={key} className="break-words px-1 py-0.5">
                    {label}
                    {source.verification_status === "USER_MATERIAL" ? (
                      <span className="ml-1 text-[10px] text-muted">
                        (uploaded material)
                      </span>
                    ) : null}
                  </li>
                );
              })}
            </ul>
          </div>
        ) : null}

        {message.attachments && message.attachments.length > 0 ? (
          <div className={cn("mt-2 flex flex-wrap gap-2", isUser ? "justify-end" : "justify-start")}>
            {message.attachments.map((att) => (
              <div
                key={att.id}
                className="flex items-center gap-2 rounded-md border border-border bg-surface px-2 py-1 text-xs text-muted"
              >
                <span className="max-w-[220px] truncate">{att.original_filename}</span>
                {att.status === "failed" || att.error ? (
                  <span className="text-orange-deep font-medium">
                    {att.error || "Upload failed"}
                  </span>
                ) : null}
              </div>
            ))}
          </div>
        ) : null}
      </div>

      <EvidencePanel
        key={activeEvidenceId ?? "closed"}
        evidenceId={activeEvidenceId}
        open={activeEvidenceId !== null}
        onClose={() => setActiveEvidenceId(null)}
      />
    </article>
  );
}
