"use client";

import { ChevronLeftIcon, CalculatorIcon, SettingsIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { cn } from "@/lib/cn";

interface ChatHeaderProps {
  course?: { title: string; code?: string | null; department?: string | null };
  conversationTitle: string;
  onBack?: () => void;
  onOpenTools?: () => void;
  className?: string;
}

export function ChatHeader({
  course,
  conversationTitle,
  onBack,
  onOpenTools,
  className,
}: ChatHeaderProps) {
  return (
    <div
      className={cn(
        "flex items-center justify-between gap-3 border-b border-border bg-surface px-5 py-4 sm:px-6 sticky top-0 z-10",
        className,
      )}
    >
      <div className="flex min-w-0 items-center gap-3">
        {onBack ? (
          <Button
            variant="ghost"
            size="icon"
            onClick={onBack}
            aria-label="Back to conversations"
            className="h-9 w-9 shrink-0"
          >
            <ChevronLeftIcon size={17} />
          </Button>
        ) : null}
        <div className="min-w-0">
          <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">
            Conversation
          </p>
          <h2 className="font-editorial text-base font-semibold leading-snug text-ink truncate">
            {conversationTitle}
          </h2>
        </div>
      </div>

      <div className="flex items-center gap-2">
        {course ? (
          <div className="flex items-center gap-2 rounded-lg border border-border bg-blue-light px-2.5 py-1.5 text-sm">
            <CalculatorIcon size={14} className="text-blue-deep" />
            <span className="font-medium text-ink">{course.title}</span>
            {course.code ? (
              <span className="mx-1 text-[10px] text-muted">·</span>
            ) : null}
            {course.code ? (
              <span className="text-[11px] text-muted uppercase tracking-[0.08em]">{course.code}</span>
            ) : null}
          </div>
        ) : null}
        <Button
          variant="ghost"
          size="sm"
          onClick={onOpenTools}
          aria-label="Open academic tools library"
          className="h-9 shrink-0"
        >
          <CalculatorIcon size={15} className="mr-1.5" />
          Tools library
        </Button>
        <Button variant="ghost" size="icon" aria-label="Conversation settings" className="h-9 w-9 shrink-0">
          <SettingsIcon size={17} />
        </Button>
      </div>
    </div>
  );
}
