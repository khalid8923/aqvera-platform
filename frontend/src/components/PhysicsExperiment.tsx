"use client";

import { cn } from "@/lib/cn";
import { VectorIcon, ForceIcon } from "@/components/Icons";

interface PhysicsExperimentProps {
  label?: string;
  rows: Array<{ label: string; value: string | number }>;
  description?: string;
  className?: string;
}

export function PhysicsExperiment({
  label,
  rows,
  description,
  className,
}: PhysicsExperimentProps) {
  return (
    <div
      className={cn(
        "relative rounded-xl border border-physics-grid/40 bg-surface shadow-sm",
        className,
      )}
    >
      <div className="absolute top-4 left-4 text-[10px] font-mono text-physics-deep/60 uppercase tracking-tighter">
        {label ?? "Experiment"}
      </div>

      <div className="px-4 py-3">
        {description && (
          <p className="mb-2 text-[11px] leading-relaxed text-muted">{description}</p>
        )}
        <div className="grid grid-cols-2 gap-2">
          {rows.map((row, i) => (
            <div key={i} className="rounded-lg border border-physics-grid/40 bg-physics-light/40 p-2">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-medium text-physics-deep">{row.label}</span>
                <span className="text-[11px] font-mono text-ink">{row.value}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="border-t border-physics-grid/40 px-4 py-2 flex items-center justify-between gap-2">
        <VectorIcon size={12} className="text-physics-deep/40" />
        <span className="text-[10px] text-physics-deep/40 uppercase tracking-tighter">
          Experimental physics lab
        </span>
        <ForceIcon size={12} className="text-physics-deep/40" />
      </div>
    </div>
  );
}
