"use client";

import { cn } from "@/lib/cn";

interface BlueprintSchematicProps {
  className?: string;
}

export function BlueprintSchematic({ className }: BlueprintSchematicProps) {
  return (
    <div
      className={cn(
        "relative w-full h-64 overflow-hidden rounded-xl border border-blueprint-grid/40 bg-blueprint-light/20",
        className,
      )}
    >
      <svg
        className="absolute inset-0 w-full h-full text-blueprint-deep/60"
        viewBox="0 0 200 140"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        {/* Title block */}
        <rect x="10" y="110" width="180" height="25" fill="none" stroke="currentColor" strokeWidth="2" />
        <text x="15" y="125" fontSize="10" fontFamily="monospace" fill="currentColor" opacity="80">
          Engineering schematic · illustrative
        </text>
        <text x="150" y="125" fontSize="10" fontFamily="monospace" fill="currentColor" opacity="80">
          Scale 1:100
        </text>

        {/* Structural beam */}
        <line x1="30" y1="60" x2="170" y2="60" stroke="currentColor" strokeWidth="3" />
        <rect x="25" y="55" width="5" height="10" fill="currentColor" />
        <rect x="170" y="55" width="5" height="10" fill="currentColor" />

        {/* Support pillars */}
        <rect x="35" y="75" width="4" height="25" fill="currentColor" />
        <rect x="161" y="75" width="4" height="25" fill="currentColor" />

        {/* Load indicator */}
        <line x1="100" y1="50" x2="100" y2="40" stroke="measurement" strokeWidth="2" />
        <polygon points="100,40 95,46 105,46" fill="measurement" />
        <text x="90" y="35" fontSize="9" fontFamily="monospace" fill="measurement" opacity="80">
          F
        </text>

        {/* Dimension lines */}
        <line x1="30" y1="85" x2="170" y2="85" stroke="currentColor" strokeWidth="1" />
        <path d="M30 82 L30 88 M170 82 L170 88" stroke="currentColor" strokeWidth="1" />
        <text x="95" y="95" fontSize="9" fontFamily="monospace" fill="currentColor" opacity="80">
          L
        </text>

        {/* Cross section detail */}
        <circle cx="60" y="95" r="12" fill="none" stroke="currentColor" strokeWidth="1.5" />
        <circle cx="60" cy="95" r="6" fill="none" stroke="schematic" strokeWidth="1" />
        <text x="52" y="112" fontSize="9" fontFamily="monospace" fill="currentColor" opacity="80">
          Section A-A
        </text>
      </svg>

      <div className="absolute bottom-4 left-4 text-[10px] font-mono text-blueprint/60 uppercase tracking-tighter">
        Schematic drawing
      </div>
    </div>
  );
}
