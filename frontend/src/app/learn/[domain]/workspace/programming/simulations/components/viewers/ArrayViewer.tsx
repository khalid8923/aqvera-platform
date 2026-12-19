"use client";

import * as React from "react";
import { cn } from "@/lib/cn";
import type { SimFrame } from "@/lib/simulation";

interface ArrayViewerProps {
  state: unknown;
  frame: SimFrame | null;
}

const highlightStyle = (isHighlighted: boolean, isComparing: boolean, isSwapping: boolean, isFound: boolean) => {
  if (isFound) return "bg-success-fill text-success-text border border-success";
  if (isSwapping) return "bg-baby-blue-deep/30 text-ink border border-baby-blue-deep";
  if (isComparing) return "bg-orange-light/50 text-orange-deep border border-orange";
  if (isHighlighted) return "bg-baby-blue/30 text-ink border border-baby-blue";
  return "bg-surface text-ink border border-border";
};

export function ArrayViewer({ state, frame }: ArrayViewerProps) {
  const typed = state as { values?: number[]; comparing?: [number, number] | null; swapping?: [number, number] | null; foundIndex?: number | null; checkedIndex?: number | null } | null;
  const values = typed?.values ?? [];
  const comparing = typed?.comparing ?? null;
  const swapping = typed?.swapping ?? null;
  const foundIndex = typed?.foundIndex ?? null;
  const checkedIndex = typed?.checkedIndex ?? null;
  const highlights = frame?.highlights ?? [];
  const focus = frame?.focus ?? null;

  if (values.length === 0) {
    return (
      <div className="bg-surface border border-border rounded-lg p-10 text-center">
        <p className="text-muted">No data to display.</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center gap-4 min-h-[200px]">
      <div className="flex items-end gap-1">
        {values.map((value, index) => {
          const isFound = foundIndex === index;
          const isComparing = comparing ? comparing.includes(index) : false;
          const isSwapping = swapping ? swapping.includes(index) : false;
          const isHighlighted = highlights.includes(String(index));
          const height = Math.max(20, 12 + (value / 50) * 90);
          return (
            <div
              key={index}
              className={cn(
                "flex flex-col items-center justify-end gap-1 transition-all duration-200 motion-reduce:transition-none",
                highlightStyle(isHighlighted, isComparing, isSwapping, isFound),
                "relative group min-w-[36px] rounded-md px-2 py-1 text-xs font-mono font-semibold"
              )}
              style={{ height }}
              title={`Index ${index}: ${value}`}
            >
              <span className="absolute -top-6 text-[10px] text-muted">{index}</span>
              <span>{value}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
