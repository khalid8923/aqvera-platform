"use client";

import { FlaskIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface ScientificDiagramProps {
  className?: string;
}

export function ScientificDiagram({ className }: ScientificDiagramProps) {
  return (
    <div
      className={cn("rounded-xl border border-border bg-surface p-5", className)}
    >
      <div className="flex items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
          <FlaskIcon size={13} className="text-orange-deep" />
          Scientific diagram
        </div>
        <Badge tone="neutral">Sample preview</Badge>
      </div>

      <div className="flex items-center justify-between mb-3">
        <h3 className="font-editorial text-base font-semibold text-ink">Simple electric circuit</h3>
        <span className="text-xs text-muted">Figure 1 · illustrative</span>
      </div>

      <div
        className="flex items-center justify-center h-48 rounded-lg border border-border bg-surface-secondary"
      >
        <svg
          width="220"
          height="140"
          viewBox="0 0 220 140"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="text-ink"
        >
          <rect x="20" y="40" width="70" height="60" />
          <circle cx="55" cy="100" r="14" fill="var(--color-orange-light)" stroke="currentColor" strokeWidth="2" />
          <path d="M55 86 55 112" />
          <line x1="90" y1="70" x2="150" y2="70" />
          <rect x="150" y="55" width="40" height="30" rx="4" />
          <line x1="190" y1="70" x2="200" y2="70" />
          <line x1="200" y1="40" x2="200" y2="100" />
          <line x1="20" y1="100" x2="200" y2="100" />
          <text x="55" y="130" textAnchor="middle" fontSize="11" fill="var(--color-muted)">
            Battery
          </text>
          <text x="170" y="130" textAnchor="middle" fontSize="11" fill="var(--color-muted)">
            Lamp
          </text>
        </svg>
      </div>

      <div className="space-y-2">
        <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">Labels and annotations</p>
        <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-ink leading-relaxed">
          <li>Power source provides potential difference.</li>
          <li>Conductors carry current around the closed loop.</li>
          <li>Lamp converts electrical energy to light and heat.</li>
        </ul>
      </div>

      <p className="mt-4 text-[11px] uppercase tracking-wider text-muted/70 text-center">
        Illustrative only · no diagram engine
      </p>
    </div>
  );
}
