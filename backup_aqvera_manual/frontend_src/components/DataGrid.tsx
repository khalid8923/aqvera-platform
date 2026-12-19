"use client";

import { cn } from "@/lib/cn";

interface DataGridProps {
  className?: string;
}

export function DataGrid({ className }: DataGridProps) {
  return (
    <div
      className={cn(
        "relative w-full overflow-hidden rounded-xl border border-analytics-grid/40 bg-analytics-light/30",
        className,
      )}
    >
      {/* Subtle grid background like data analytics dashboard */}
      <svg
        className="absolute inset-0 w-full h-full opacity-30"
        width="100%"
        height="100%"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <defs>
          <pattern id="analyticsGrid" x="0" y="0" width="25" height="25" patternUnits="userSpaceOnUse">
            <path d="M 25 0 L 0 0 0 25" fill="none" stroke="currentColor" stroke-width="1" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#analyticsGrid)" />
      </svg>

      {/* Dashboard border */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute bottom-0 left-0 right-0 h-1 border-b border-analytics/60" />
        <div className="absolute bottom-4 left-4 text-[10px] font-mono text-analytics-deep/60 uppercase tracking-tighter">
          Data analytics dashboard · illustrative
        </div>
        <div className="absolute bottom-4 right-4 text-[10px] font-mono text-analytics-deep/60 uppercase tracking-tighter">
          Sheet 1 of 1
        </div>
      </div>
    </div>
  );
}
