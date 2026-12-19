"use client";

import { cn } from "@/lib/cn";

interface AISystemsExperimentProps {
  label?: string;
  rows: Array<{ label: string; value: string }>;
  description?: string;
  className?: string;
}

export function AISystemsExperiment({
  label,
  rows,
  description,
  className,
}: AISystemsExperimentProps) {
  return (
    <section
      className={cn(
        "rounded-xl border border-border bg-surface p-5 flex flex-col shadow-sm",
        className,
      )}
    >
      {label && (
        <div className="flex items-center justify-between gap-3 mb-3">
          <span className="text-xs font-semibold uppercase tracking-[0.12em] text-ai-deep">
            {label}
          </span>
        </div>
      )}
      <div className="space-y-2">
        {rows.map((row, i) => (
          <div
            key={i}
            className="flex items-center justify-between gap-2 px-3 py-2 rounded-lg border border-surface-secondary"
          >
            <span className="text-xs text-muted">{row.label}</span>
            <span className="text-xs font-mono text-ink">{row.value}</span>
          </div>
        ))}
      </div>
      {description && (
        <p className="mt-3 text-[10px] text-muted/70">{description}</p>
      )}
    </section>
  );
}
