"use client";

import { cn } from "@/lib/cn";

interface EduEmptyStateProps {
  icon: React.ReactNode;
  title: string;
  description?: string;
  action?: React.ReactNode;
  className?: string;
}

export function EduEmptyState({
  icon,
  title,
  description,
  action,
  className,
}: EduEmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center rounded-xl border border-dashed border-border bg-surface px-6 py-14 text-center",
        className,
      )}
    >
      <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-surface-secondary text-muted">
        {icon}
      </div>
      <h2 className="font-editorial text-xl font-semibold text-ink">{title}</h2>
      {description && (
        <p className="mt-2 max-w-sm text-sm leading-relaxed text-muted">{description}</p>
      )}
      {action && <div className="mt-6 flex flex-wrap justify-center gap-3">{action}</div>}
    </div>
  );
}
