"use client";

import { Math } from "@/components/Math";
import { SparkIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface MathSolutionProps {
  className?: string;
}

export function MathSolution({ className }: MathSolutionProps) {
  return (
    <div
      className={cn(
        "rounded-xl border border-border bg-surface p-5",
        className,
      )}
    >
      <div className="flex items-center justify-between gap-2 mb-3">
        <span className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
          <SparkIcon size={13} className="text-orange-deep" />
          Mathematical solution
        </span>
        <Badge tone="neutral">Sample preview</Badge>
      </div>

      <div className="space-y-3">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">Problem statement</p>
          <p className="mt-1 text-sm text-ink leading-relaxed">
            Solve for <span className="font-mono">x</span>: <Math expression="x^2 - 5x + 6 = 0" inline />
          </p>
        </div>

        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">Formula</p>
          <div className="mt-1 rounded-md border border-border bg-surface-secondary p-3 font-mono text-sm text-ink whitespace-pre-wrap">
            <Math expression="x = (-b ± √(b² − 4ac)) / 2a" inline />
          </div>
        </div>

        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">Substitution</p>
          <div className="mt-1 rounded-md border border-border bg-surface-secondary p-3 font-mono text-sm text-ink whitespace-pre-wrap">
            <Math expression="a = 1, b = −5, c = 6" inline />
          </div>
        </div>

        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">Step-by-step solution</p>
          <ol className="mt-1 list-decimal space-y-1 pl-5 text-sm text-ink leading-relaxed">
            <li>
              Factor the quadratic: <Math expression="(x − 2)(x − 3) = 0" inline />
            </li>
            <li>
              Set each factor to zero: <Math expression="x − 2 = 0" inline /> or{" "}
              <Math expression="x − 3 = 0" inline />
            </li>
            <li>
              Solve: <Math expression="x = 2" inline />, <Math expression="x = 3" inline />
            </li>
          </ol>
        </div>

        <div className="pt-3 border-t border-border/40">
          <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">Final answer</p>
          <p className="mt-1 flex items-center gap-2 text-sm font-semibold text-ink">
            <Math expression="x ∈ {2, 3}" inline />
            <span className="text-xs text-muted">(two real roots)</span>
          </p>
        </div>
      </div>

      <p className="mt-4 text-[11px] uppercase tracking-wider text-muted/70 text-center">
        Illustrative only · no calculation engine
      </p>
    </div>
  );
}
