"use client";

import { cn } from "@/lib/cn";

interface MathGridProps {
  className?: string;
}

export function MathGrid({ className }: MathGridProps) {
  return (
    <div
      className={cn(
        "relative w-full overflow-hidden rounded-xl border border-math-grid/40 bg-math-light/30",
        className,
      )}
    >
      {/* Subtle grid background like notebook/grid paper */}
      <svg
        className="absolute inset-0 w-full h-full opacity-30"
        width="100%"
        height="100%"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <defs>
          <pattern id="mathGrid" x="0" y="0" width="25" height="25" patternUnits="userSpaceOnUse">
            <path d="M 25 0 L 0 0 0 25" fill="none" stroke="currentColor" stroke-width="1" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#mathGrid)" />
      </svg>

      {/* Notebook margin line */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute left-1/4 top-0 bottom-0 w-px border-l-2 border-math/40" />
        <div className="absolute bottom-4 left-4 text-[10px] font-mono text-math/60 uppercase tracking-tighter">
          Mathematical notebook · illustrative
        </div>
        <div className="absolute bottom-4 right-4 text-[10px] font-mono text-math/60 uppercase tracking-tighter">
          Sheet 1 of 1
        </div>
      </div>
    </div>
  );
}
