"use client";

import * as React from "react";
import { cn } from "@/lib/cn";
import type { SimFrame } from "@/lib/simulation";

interface StackQueueViewerProps {
  state: unknown;
  frame: SimFrame | null;
  orientation: "stack" | "queue";
}

const itemBox = (value: number | string, index: number, isHighlighted: boolean, isFocus: boolean) => {
  const base = "flex items-center justify-center rounded-md border px-3 py-2 text-xs font-mono font-semibold min-w-[40px] transition-all duration-200 motion-reduce:transition-none";
  if (isFocus) return cn(base, "bg-baby-blue-deep/30 border-baby-blue-deep text-ink");
  if (isHighlighted) return cn(base, "bg-baby-blue/30 border-baby-blue text-ink");
  return cn(base, "bg-surface text-ink border-border");
};

export function StackQueueViewer({ state, frame, orientation }: StackQueueViewerProps) {
  const typed = state as { stack?: number[]; queue?: number[] } | null;
  const items = orientation === "stack" ? (typed?.stack ?? []) : (typed?.queue ?? []);
  const highlights = frame?.highlights ?? [];
  const focus = frame?.focus ?? null;

  if (items.length === 0) {
    return (
      <div className="bg-surface border border-border rounded-lg p-10 text-center">
        <p className="text-muted">Empty {orientation}.</p>
      </div>
    );
  }

  const displayItems = orientation === "stack" ? [...items].reverse() : items;
  const topLabel = orientation === "stack" ? "top" : "front";

  return (
    <div className="flex flex-col items-center gap-4 min-h-[200px]">
      <div className="flex items-center gap-2">
        {displayItems.map((value, displayIndex) => {
          const originalIndex = orientation === "stack" ? items.length - 1 - displayIndex : displayIndex;
          return (
            <div key={displayIndex} className="flex flex-col items-center gap-1">
              <div className={itemBox(value, originalIndex, highlights.includes(String(originalIndex)), focus === String(originalIndex))}>
                {value}
              </div>
              {displayIndex === displayItems.length - 1 && (
                <span className="text-[10px] text-muted">{topLabel}</span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
