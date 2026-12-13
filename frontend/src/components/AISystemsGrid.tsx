"use client";

import { cn } from "@/lib/cn";

interface AISystemsGridProps {
  className?: string;
}

export function AISystemsGrid({ className }: AISystemsGridProps) {
  return (
    <div
      className={cn(
        "relative w-full overflow-hidden rounded-xl border border-ai-grid/40 bg-ai-light/30",
        className,
      )}
    >
      {/* Neural network grid background */}
      <svg
        className="absolute inset-0 w-full h-full opacity-30"
        width="100%"
        height="100%"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <defs>
          <pattern id="aiGrid" x="0" y="0" width="25" height="25" patternUnits="userSpaceOnUse">
            <path d="M 25 0 L 0 0 0 25" fill="none" stroke="currentColor" stroke-width="1" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#aiGrid)" />

        {/* Neural node connections */}
        <line x1="20" y1="20" x2="40" y2="80" stroke="currentColor" strokeWidth="0.5" opacity="40" />
        <line x1="40" y1="80" x2="60" y2="20" stroke="currentColor" strokeWidth="0.5" opacity="40" />
        <line x1="60" y1="20" x2="80" y2="80" stroke="currentColor" strokeWidth="0.5" opacity="40" />
        <circle cx="20" cy="20" r="1.5" fill="currentColor" opacity="40" />
        <circle cx="40" cy="80" r="1.5" fill="currentColor" opacity="40" />
        <circle cx="60" cy="20" r="1.5" fill="currentColor" opacity="40" />
        <circle cx="80" cy="80" r="1.5" fill="currentColor" opacity="40" />
        <circle cx="12" cy="12" r="2" fill="currentColor" opacity="60" />
      </svg>

      {/* Lab block border */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute bottom-0 left-0 right-0 h-1 border-b border-ai/60" />
        <div className="absolute bottom-4 left-4 text-[10px] font-mono text-ai-deep/60 uppercase tracking-tighter">
          AI engineering workspace · illustrative
        </div>
        <div className="absolute bottom-4 right-4 text-[10px] font-mono text-ai-deep/60 uppercase tracking-tighter">
          Sheet 1 of 1
        </div>
      </div>
    </div>
  );
}
