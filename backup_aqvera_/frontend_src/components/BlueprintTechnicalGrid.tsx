"use client";

import { cn } from "@/lib/cn";

interface BlueprintTechnicalGridProps {
  className?: string;
}

export function BlueprintTechnicalGrid({ className }: BlueprintTechnicalGridProps) {
  return (
    <div
      className={cn(
        "relative w-full overflow-hidden rounded-xl border border-blueprint-grid/40 bg-blueprint-light/20",
        className,
      )}
    >
      {/* Blueprint grid background */}
      <svg
        className="absolute inset-0 w-full h-full opacity-40"
        width="100%"
        height="100%"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <defs>
          <pattern id="blueprintGrid" x="0" y="0" width="20" height="20" patternUnits="userSpaceOnUse">
            <path d="M 20 0 L 0 0 0 20" fill="none" stroke="currentColor" stroke-width="1" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#blueprintGrid)" stroke="currentColor" />
      </svg>

      {/* Title block border (blueprint style) */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute bottom-0 left-0 right-0 h-1 border-b border-blueprint/60" />
        <div className="absolute bottom-0 left-0 w-1/4 border-r border-blueprint/60" />
        <div className="absolute bottom-4 left-4 text-[10px] font-mono text-blueprint/60 uppercase tracking-tighter">
          Technical drawing · illustrative
        </div>
        <div className="absolute bottom-4 right-4 text-[10px] font-mono text-blueprint/60 uppercase tracking-tighter">
          Sheet 1 of 1
        </div>
      </div>
    </div>
  );
}
