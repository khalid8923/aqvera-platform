"use client";

import { useCallback, useRef } from "react";
import { AttachIcon, SendIcon, StopIcon, TrashIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { cn } from "@/lib/cn";
import type { Attachment } from "@/lib/types";

const ACCEPTED_TYPES =
  "application/pdf, application/vnd.openxmlformats-officedocument.wordprocessingml.document, application/vnd.openxmlformats-officedocument.presentationml.application, application/vnd.ms-excel, text/csv, text/plain, text/x-python, text/javascript, application/json, image/*, .py, .js, .ts, .tsx, .jsx, .html, .css, .md, .txt";

interface ConversationComposerProps {
  input: string;
  onInputChange: (value: string) => void;
  onSubmit: () => void;
  attachments: Attachment[];
  onAddAttachment: (file: File) => void;
  onRemoveAttachment: (id: string) => void;
  disabled?: boolean;
  sending?: boolean;
  onStop?: () => void;
  showModeSelector?: boolean;
  mode?: string;
  onModeChange?: (mode: string) => void;
  textareaId?: string;
  className?: string;
}

export function ConversationComposer({
  input,
  onInputChange,
  onSubmit,
  attachments,
  onAddAttachment,
  onRemoveAttachment,
  disabled = false,
  sending = false,
  onStop,
  showModeSelector = false,
  mode,
  onModeChange,
  textareaId,
  className,
}: ConversationComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleTextareaChange = (event: React.ChangeEvent<HTMLTextAreaElement>) => {
    onInputChange(event.target.value);
    textareaRef.current = event.target;
  };

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    onAddAttachment(file);
    event.target.value = "";
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      onSubmit();
    }
  };

  const autoResize = useCallback(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, []);

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit();
      }}
      className={cn("shrink-0 border-t border-border bg-surface p-4 sm:p-6", className)}
    >
      {showModeSelector && mode && onModeChange ? (
        <div className="mb-3 flex flex-wrap items-center gap-2 text-xs">
          <span className="font-semibold text-muted uppercase tracking-[0.12em]">
            Explain as…
          </span>
          {[
            { id: "explain", label: "Explain clearly" },
            { id: "simplify", label: "Simplify" },
            { id: "step_by_step", label: "Step by step" },
            { id: "examples", label: "Examples" },
            { id: "practice", label: "Practice" },
            { id: "summary", label: "Summarize" },
            { id: "misconception", label: "Misconceptions" },
          ].map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => onModeChange(m.id)}
              className={cn(
                "flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue",
                mode === m.id
                  ? "bg-orange-fill text-white border-orange"
                  : "bg-surface border-border text-ink hover:bg-surface-secondary hover:border-border/40",
              )}
            >
              {m.label}
            </button>
          ))}
        </div>
      ) : null}

      <div className="relative">
        <textarea
          id={textareaId}
          ref={(el) => {
            textareaRef.current = el;
            autoResize();
          }}
          value={input}
          onChange={handleTextareaChange}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything about your courses…"
          rows={1}
          disabled={disabled || sending}
          className="max-h-40 min-h-10 flex-1 resize-y border-0 bg-transparent px-2 py-2 text-sm leading-6 text-ink placeholder:text-muted focus:outline-none"
          aria-label="Message to AQVERA"
        />
        {attachments.length > 0 ? (
          <div className="absolute right-2 top-2 flex flex-wrap gap-1.5">
            {attachments.map((att) => (
              <div
                key={att.id}
                className="flex items-center gap-1.5 rounded-md border border-border bg-surface px-2 py-1"
              >
                <span className="text-xs text-muted truncate max-w-[120px]">
                  {att.original_filename}
                </span>
                <button
                  type="button"
                  onClick={() => onRemoveAttachment(att.id)}
                  className="flex h-6 w-6 items-center justify-center rounded text-muted hover:bg-orange-light hover:text-orange-deep focus-visible:outline-none"
                  aria-label={`Remove ${att.original_filename}`}
                >
                  <TrashIcon size={12} />
                </button>
              </div>
            ))}
            <label
              htmlFor="composer-attach"
              className="flex h-8 w-8 items-center justify-center rounded-full border border-border bg-surface text-ink hover:bg-surface-secondary hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
              aria-label="Add attachment"
            >
              <AttachIcon size={16} />
              <input
                id="composer-attach"
                type="file"
                accept={ACCEPTED_TYPES}
                onChange={handleFileSelect}
                className="sr-only"
                disabled={disabled || sending}
              />
            </label>
          </div>
        ) : (
            <label
              htmlFor="composer-attach"
              className="absolute right-2 top-2 flex h-8 w-8 items-center justify-center rounded-full border border-border bg-surface text-ink hover:bg-surface-secondary hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
              aria-label="Add attachment"
            >
            <AttachIcon size={16} />
            <input
              id="composer-attach"
              type="file"
              accept={ACCEPTED_TYPES}
              onChange={handleFileSelect}
              className="sr-only"
              disabled={disabled || sending}
            />
          </label>
        )}
      </div>

      {sending && onStop ? (
        <Button
          type="button"
          variant="danger"
          size="sm"
          onClick={onStop}
          disabled={disabled}
        >
          <StopIcon size={14} />
          Stop
        </Button>
      ) : (
        <Button type="submit" disabled={(!input.trim() && attachments.length === 0) || disabled || sending} loading={sending}>
          {!sending ? <SendIcon size={16} /> : null}
          Send
        </Button>
      )}
    </form>
  );
}
