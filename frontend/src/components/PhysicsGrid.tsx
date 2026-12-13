"use client";

import { cn } from "@/lib/cn";

interface PhysicsGridProps {
  className?: string;
}

export function PhysicsGrid({ className }: PhysicsGridProps) {
  return (
    <div
      className={cn(
        "relative w-full overflow-hidden rounded-xl border border-physics-grid/40 bg-physics-light/30",
        className,
      )}
    >
      {/* Subtle coordinate grid background */}
      <svg
        className="absolute inset-0 w-full h-full opacity-30"
        width="100%"
        height="100%"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <defs>
          <pattern id="physicsGrid" x="0" y="0" width="25" height="25" patternUnits="userSpaceOnUse">
            <path d="M 25 0 L 0 0 0 25" fill="none" stroke="currentColor" stroke-width="1" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#physicsGrid)" />

        {/* X and Y axes lines */}
        <line x1="0" y1="50" x2="100" y2="50" stroke="currentColor" strokeWidth="0.5" opacity="50" />
        <line x1="50" y1="0" x2="50" y2="100" stroke="currentColor" strokeWidth="0.5" opacity="50" />
      </svg>

      {/* Axis labels */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute bottom-4 left-4 text-[10px] font-mono text-physics-deep/60 uppercase tracking-tighter">
          Physics lab · illustrative
        </div>
        <div className="absolute bottom-4 right-4 text-[10px] font-mono text-physics-deep/60 uppercase tracking-tighter">
          Sheet 1 of 1
        </div>
      </div>
    </div>
  );
}
