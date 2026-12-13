"use client";

import { cn } from "@/lib/cn";

interface BioDNAMotifProps {
  className?: string;
}

export function BioDNAMotif({ className }: BioDNAMotifProps) {
  return (
    <div
      className={cn(
        "relative w-full h-48 overflow-hidden rounded-2xl border border-green/20 bg-green-light/30",
        className,
      )}
    >
      <svg
        className="absolute inset-0 w-full h-full text-green-deep/20"
        viewBox="0 0 200 160"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <path
          d="M10 80 Q 50 20 90 80 T 170 80"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        />
        <path
          d="M10 80 Q 50 140 90 80 T 170 80"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        />
        {/* Base pairs */}
        <line x1="50" y1="60" x2="50" y2="100" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
        <line x1="90" y1="60" x2="90" y2="100" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
        <line x1="130" y1="60" x2="130" y2="100" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
        {/* Bases */}
        <circle cx="50" cy="65" r="3" fill="currentColor" opacity="60" />
        <circle cx="50" cy="95" r="3" fill="currentColor" opacity="60" />
        <circle cx="90" cy="65" r="3" fill="currentColor" opacity="60" />
        <circle cx="90" cy="95" r="3" fill="currentColor" opacity="60" />
        <circle cx="130" cy="65" r="3" fill="currentColor" opacity="60" />
        <circle cx="130" cy="95" r="3" fill="currentColor" opacity="60" />
      </svg>

      <div className="absolute bottom-4 left-4 text-[10px] uppercase tracking-tighter text-green-deep/60 font-semibold">
        DNA motif
      </div>
    </div>
  );
}
