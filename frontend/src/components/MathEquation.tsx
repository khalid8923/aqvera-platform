"use client";

import { cn } from "@/lib/cn";
import { PiIcon, SigmaIcon } from "@/components/Icons";

interface MathEquationProps {
  label?: string;
  equation: string;
  description?: string;
  className?: string;
}

export function MathEquation({
  label,
  equation,
  description,
  className,
}: MathEquationProps) {
  return (
    <div
      className={cn(
        "relative rounded-xl border border-math-grid/40 bg-surface shadow-sm",
        className,
      )}
    >
      <div className="absolute top-4 left-4 text-[10px] font-mono text-math/60 uppercase tracking-tighter">
        {label ?? "Equation"}
      </div>

      <div className="px-4 py-3">
        <div className="font-serif text-lg font-semibold text-ink italic">
          {equation}
        </div>
        {description && (
          <p className="mt-1 text-[11px] leading-relaxed text-muted">
            {description}
          </p>
        )}
      </div>

      <div className="border-t border-math-grid/40 px-4 py-2 flex items-center justify-between gap-2">
        <PiIcon size={12} className="text-math/40" />
        <span className="text-[10px] text-math/40 uppercase tracking-tighter">
          Elegant equation layout
        </span>
        <SigmaIcon size={12} className="text-math/40" />
      </div>
    </div>
  );
}
