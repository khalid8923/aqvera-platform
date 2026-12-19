"use client";

import { cn } from "@/lib/cn";

interface BioCellVisualProps {
  className?: string;
}

export function BioCellVisual({ className }: BioCellVisualProps) {
  return (
    <div
      className={cn(
        "relative w-full h-64 overflow-hidden rounded-2xl border border-green/20 bg-green-light/30",
        className,
      )}
    >
      {/* Outer cell membrane */}
      <div
        className="absolute inset-0 rounded-2xl border-2 border-green/40 bg-surface/60 blur-md"
        aria-hidden="true"
      />
      {/* Nucleus */}
      <div
        className="absolute top-1/4 left-1/4 w-20 h-20 rounded-full bg-green-deep/10 border border-green-deep/30 shadow-[0_0_20px_rgba(5,150,105,0.15)]"
        aria-hidden="true"
      />
      <div
        className="absolute top-1/4 left-1/4 w-8 h-8 rounded-full bg-green-deep"
        aria-hidden="true"
      />
      {/* Mitochondria */}
      <div
        className="absolute bottom-1/3 right-1/4 w-12 h-8 rounded-lg bg-orange-light/60 border border-orange-deep/40 rotate-6 shadow-sm"
        aria-hidden="true"
      />
      {/* Vacuoles */}
      <div
        className="absolute top-1/3 right-1/5 w-6 h-6 rounded-full bg-blue-light/50 border border-blue/30"
        aria-hidden="true"
      />
      <div
        className="absolute bottom-1/4 left-1/5 w-4 h-4 rounded-full bg-blue-light/50 border border-blue/30"
        aria-hidden="true"
      />
      {/* Cytoplasm details */}
      <div className="absolute top-1/5 left-2/5 w-1 h-4 bg-green/20 rounded-full" aria-hidden="true" />
      <div className="absolute top-2/5 left-3/4 w-1 h-6 bg-green/20 rounded-full" aria-hidden="true" />
      <div className="absolute bottom-1/5 left-1/3 w-1 h-3 bg-green/20 rounded-full" aria-hidden="true" />
      <div className="absolute bottom-1/6 right-1/6 w-1 h-5 bg-green/20 rounded-full" aria-hidden="true" />
      <div className="absolute top-1/6 right-2/5 w-2 h-2 rounded-full bg-green-deep/20" aria-hidden="true" />
      <div className="absolute bottom-2/5 left-2/3 w-2 h-2 rounded-full bg-green-deep/20" aria-hidden="true" />

      <div className="absolute bottom-4 left-4 text-[10px] uppercase tracking-tighter text-green-deep/60 font-semibold">
        Cell structure illustration
      </div>
    </div>
  );
}
