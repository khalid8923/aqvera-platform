"use client";

import { cn } from "@/lib/cn";
import { BookIcon } from "@/components/Icons";

interface EduResourceListProps {
  resources?: string | null;
  className?: string;
}

export function EduResourceList({ resources, className }: EduResourceListProps) {
  if (!resources?.trim()) return null;

  const items = resources
    .split(/\n+/)
    .map((item) => item.trim())
    .filter(Boolean);

  return (
    <section className={cn("space-y-3", className)}>
      <h3 className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
        Resources and references
      </h3>
      <ul className="space-y-2">
        {items.map((item, index) => (
          <li key={index} className="flex items-start gap-3">
            <BookIcon size={14} className="shrink-0 text-muted mt-0.5" />
            <span className="text-sm text-ink leading-relaxed">{item}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
