"use client";

import { cn } from "@/lib/cn";
import { BookIcon, ClockIcon, CheckIcon, PlayIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";

interface EduAssessmentEntryProps {
  title: string;
  description?: string | null;
  type?: string | null;
  status?: string | null;
  score?: number | null;
  timeLimitMinutes?: number | null;
  onStart?: () => void;
  onReview?: () => void;
  className?: string;
}

export function EduAssessmentEntry({
  title,
  description,
  type,
  status,
  score,
  timeLimitMinutes,
  onStart,
  onReview,
  className,
}: EduAssessmentEntryProps) {
  const statusConfig: Record<string, { label: string; tone: string }> = {
    not_started: { label: "Not started", tone: "outline" },
    in_progress: { label: "In progress", tone: "neutral" },
    completed: { label: "Completed", tone: "neutral" },
  };

  const cfg = statusConfig[status ?? "not_started"];

  return (
    <article
      className={cn(
        "group rounded-xl border border-border bg-surface p-4 hover:border-blue/50 transition-colors",
        className,
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="font-medium text-ink leading-snug">{title}</h3>
          {description && (
            <p className="mt-1 text-sm text-muted line-clamp-1">{description}</p>
          )}
          <div className="mt-2 flex items-center gap-3 text-xs text-muted">
            {type && (
              <span className="flex items-center gap-1">
                <BookIcon size={12} />
                {type}
              </span>
            )}
            {timeLimitMinutes != null && (
              <span className="flex items-center gap-1">
                <ClockIcon size={12} />
                {timeLimitMinutes} min
              </span>
            )}
            {score != null && (
              <span className="flex items-center gap-1 font-medium text-ink">
                Score: {score}%
              </span>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <Badge tone={cfg.tone as "neutral" | "warm" | "outline" | "baby-blue"} className="px-2 py-1 text-xs">
            {cfg.label}
          </Badge>
        </div>
      </div>

      <div className="mt-4 flex items-center gap-2">
        {onStart && status !== "completed" ? (
          <Button variant="ghost" size="sm" onClick={onStart} className="flex-1 whitespace-nowrap">
            <PlayIcon size={14} className="mr-1" />
            Start
          </Button>
        ) : null}
        {onReview && status === "completed" ? (
          <Button variant="ghost" size="sm" onClick={onReview} className="flex-1 whitespace-nowrap">
            <CheckIcon size={14} className="mr-1" />
            Review
          </Button>
        ) : null}
      </div>
    </article>
  );
}
