"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import { BookIcon, ClockIcon, ChevronRightIcon, DnaIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";

export interface LearningPathSummary {
  id: string;
  label: string;
  description: string | null;
  subject?: string | null;
  level?: string | null;
  courseCount?: number;
  estimatedHours?: number | null;
  progress?: number | null;
  status?: string | null;
}

interface EduLearningPathCardProps {
  path: LearningPathSummary;
  className?: string;
}

export function EduLearningPathCard({ path, className }: EduLearningPathCardProps) {
  const levelTone: Record<string, string> = {
    beginner: "bg-success-light text-success",
    intermediate: "bg-baby-blue text-baby-blue-text",
    advanced: "bg-orange-light text-orange-deep",
  };

  return (
    <article
      className={cn(
        "group rounded-xl border border-border bg-surface p-5 hover:border-blue/50 hover:shadow-sm transition-colors",
        className,
      )}
    >
      <div className="flex flex-col gap-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <Link
              href={`/learn/biology/paths/${path.id}`}
              className="inline-block min-w-0"
            >
              <h3 className="font-editorial text-lg font-semibold text-ink leading-snug group-hover:text-blue-deep">
                {path.label}
              </h3>
            </Link>
            {path.subject && (
              <p className="mt-1 text-xs text-muted">{path.subject}</p>
            )}
          </div>
          <div className="flex items-center gap-2 shrink-0">
            {path.level ? (
              <Badge
                tone="neutral"
                className={cn("px-2 py-1", levelTone[path.level] ?? "bg-surface text-muted")}
              >
                {path.level.charAt(0).toUpperCase() + path.level.slice(1)}
              </Badge>
            ) : null}
            <DnaIcon size={14} className="text-muted/40 shrink-0" />
          </div>
        </div>

        {path.description && (
          <p className="text-sm leading-relaxed text-muted line-clamp-2">
            {path.description}
          </p>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
          {path.courseCount != null && (
            <span className="flex items-center gap-1">
              <BookIcon size={12} />
              {path.courseCount} course{path.courseCount === 1 ? "" : "s"}
            </span>
          )}
          {path.estimatedHours != null && (
            <span className="flex items-center gap-1">
              <ClockIcon size={12} />
              {path.estimatedHours} hours
            </span>
          )}
          {path.progress != null && (
            <span className="flex items-center gap-1 font-medium text-ink">
              {path.progress}% complete
            </span>
          )}
        </div>

        {path.progress != null && path.progress > 0 && (
          <div className="mt-3 h-1.5 w-full rounded-full bg-surface-secondary overflow-hidden">
            <div
              className="h-full bg-blue-fill transition-all duration-500"
              style={{ width: `${Math.min(path.progress, 100)}%` }}
            />
          </div>
        )}
      </div>
    </article>
  );
}
