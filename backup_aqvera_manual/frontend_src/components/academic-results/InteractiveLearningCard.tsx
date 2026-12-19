"use client";

import { ClipboardIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface InteractiveLearningCardProps {
  className?: string;
}

export function InteractiveLearningCard({ className }: InteractiveLearningCardProps) {
  const options = [
    { label: "A", text: "4.5 m/s²" },
    { label: "B", text: "9.8 m/s²" },
    { label: "C", text: "15 m/s²" },
    { label: "D", text: "0 m/s²" },
  ];

  return (
    <div
      className={cn("rounded-xl border border-border bg-surface p-5", className)}
    >
      <div className="flex items-center justify-between gap-2 mb-4">
        <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
          <ClipboardIcon size={13} className="text-orange-deep" />
          Interactive learning card
        </div>
        <Badge tone="neutral">Sample preview</Badge>
      </div>

      <div className="space-y-4">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">Question</p>
          <p className="mt-1 text-sm leading-relaxed text-ink">
            A 5 kg object is pushed with a force of 20 N on a frictionless surface. What is its acceleration?
          </p>
        </div>

        <div className="grid grid-cols-2 gap-2">
          {options.map((option) => (
            <button
              key={option.label}
              type="button"
              disabled
              className="flex items-center justify-between rounded-md border border-border bg-surface px-3 py-2.5 text-sm text-left text-ink transition-colors hover:bg-surface-secondary disabled:opacity-100"
            >
              <span>{option.text}</span>
              <span className="text-[10px] font-semibold text-muted">{option.label}</span>
            </button>
          ))}
        </div>

        <div className="mt-4 rounded-lg border border-border bg-surface-secondary p-3">
          <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">Explanation</p>
          <p className="mt-1 text-sm leading-relaxed text-ink">
            Using             Newton&apos;s second law <span className="font-mono">F = ma</span>, acceleration is{" "}
            <span className="font-semibold text-ink">a = F / m = 20 / 5 = 4.5 m/s²</span>.
          </p>
        </div>
      </div>

      <div className="mt-5 border-t border-border pt-4">
        <Button variant="ghost" size="sm" onClick={() => {}} disabled>
          Check answer (future interaction)
        </Button>
        <p className="mt-2 text-[11px] text-muted text-center">
          Placeholder interaction · no assessment logic
        </p>
      </div>
    </div>
  );
}
