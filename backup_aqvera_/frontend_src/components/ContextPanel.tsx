"use client";

import { CalculatorIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface ContextPanelProps {
  onOpenTools?: () => void;
  className?: string;
}

export function ContextPanel({ onOpenTools, className }: ContextPanelProps) {
  return (
    <aside
      className={cn(
        "flex flex-col gap-5 border-l border-border bg-surface px-5 py-6 sm:px-6 h-full",
        className,
      )}
    >
      <section className="space-y-3">
        <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">
          Course context
        </p>
        <div className="space-y-2.5">
          <div className="rounded-lg border border-border bg-surface-secondary p-3">
            <p className="text-sm font-medium text-ink">General Calculus I</p>
            <p className="mt-1 text-xs text-muted">Limits, derivatives, and applications · Active course</p>
          </div>
          <div className="rounded-lg border border-border bg-surface-secondary p-3">
            <p className="text-sm font-medium text-ink">Attached materials</p>
            <p className="mt-1 text-xs text-muted">No documents attached yet. Add a file to ground the tutor.</p>
          </div>
        </div>
      </section>

      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">
            Academic tools
          </p>
          <Badge tone="neutral">Coming soon</Badge>
        </div>
        <div className="rounded-lg border border-border bg-surface-secondary p-3 text-center">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-blue-light text-blue-deep mx-auto mb-2">
            <CalculatorIcon size={18} />
          </div>
          <p className="text-sm font-medium text-ink">Tool results appear here</p>
          <p className="mt-1 text-xs text-muted">Run calculators and view step-by-step results.</p>
        </div>
      </section>

      <section className="mt-auto space-y-2 border-t border-border pt-5">
        <Button
          variant="ghost"
          onClick={onOpenTools}
          aria-label="Open academic tools library"
          className="w-full"
        >
          Open tools library
        </Button>
        <p className="text-[11px] text-muted text-center">
          Preview only · no tools integrated
        </p>
      </section>
    </aside>
  );
}
