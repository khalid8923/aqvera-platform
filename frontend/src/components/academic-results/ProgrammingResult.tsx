"use client";

import { CodeIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface ProgrammingResultProps {
  className?: string;
}

const CODE = `def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)

print(fibonacci(7))  # 13`;

const OUTPUT = `13`;

export function ProgrammingResult({ className }: ProgrammingResultProps) {
  return (
    <div
      className={cn("rounded-xl border border-border bg-surface p-5", className)}
    >
      <div className="flex items-center justify-between gap-2 mb-4">
        <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
          <CodeIcon size={13} className="text-blue-deep" />
          Programming result
        </div>
        <Badge tone="neutral">Sample preview</Badge>
      </div>

      <div className="flex items-center justify-between mb-3">
        <h3 className="font-editorial text-base font-semibold text-ink">Fibonacci (Python)</h3>
        <span className="text-xs text-muted">Illustrative output</span>
      </div>

      <div className="relative my-3 rounded-xl border border-border bg-slate-deep overflow-hidden">
        <div className="flex items-center border-b border-border/30 px-3 py-2 bg-surface-secondary/50">
          <div className="flex gap-1.5">
            <span className="h-2 w-2 rounded-full bg-red-500/60" aria-hidden="true" />
            <span className="h-2 w-2 rounded-full bg-yellow-500/60" aria-hidden="true" />
            <span className="h-2 w-2 rounded-full bg-green-500/60" aria-hidden="true" />
          </div>
          <span className="ml-auto text-[10px] text-muted">main.py</span>
        </div>
        <pre className="p-4 overflow-x-auto text-sm font-mono text-slate-text">
          <code className="block">{CODE}</code>
        </pre>
      </div>

      <div className="rounded-lg border border-border bg-surface-secondary p-3">
        <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">Output preview</p>
        <pre className="mt-1 p-3 rounded-md border border-border bg-surface font-mono text-xs text-ink whitespace-pre-wrap">
          {OUTPUT}
        </pre>
      </div>

      <p className="mt-4 text-[11px] uppercase tracking-wider text-muted/70 text-center">
        Illustrative only · no code execution
      </p>
    </div>
  );
}
