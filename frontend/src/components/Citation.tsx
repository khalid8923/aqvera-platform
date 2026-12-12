"use client";

import { cn } from "@/lib/cn";

interface CitationProps {
  title: string;
  source?: string | null;
  page?: number | null;
  section?: string | null;
  verified?: boolean;
  className?: string;
}

export function Citation({
  title,
  source,
  page,
  section,
  verified = false,
  className,
}: CitationProps) {
  const parts = [];
  if (section) parts.push(section);
  if (page != null) parts.push(`p. ${page}`);
  const loc = parts.length > 0 ? `, ${parts.join(", ")}` : "";

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-md border border-border bg-white px-2.5 py-1 text-[11px] font-medium text-muted transition-colors hover:border-blue-deep/50",
        className,
      )}
    >
      <span className="flex h-3 w-3 shrink-0 items-center justify-center rounded-full border border-current text-[7px]">
        {verified ? (
          <span className="text-success">✓</span>
        ) : (
          <span className="text-muted">S</span>
        )}
      </span>
      <span className="truncate text-ink">{title}</span>
      {loc ? (
        <span className="truncate text-muted">{loc}</span>
      ) : null}
      {source ? (
        <span className="truncate text-muted">· {source}</span>
      ) : null}
    </span>
  );
}
