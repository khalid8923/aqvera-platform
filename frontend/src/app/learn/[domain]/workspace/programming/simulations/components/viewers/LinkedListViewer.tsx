"use client";

import * as React from "react";
import { cn } from "@/lib/cn";
import type { SimFrame } from "@/lib/simulation";

interface LinkedListViewerProps {
  state: unknown;
  frame: SimFrame | null;
}

export function LinkedListViewer({ state, frame }: LinkedListViewerProps) {
  const typed = state as { nodes?: number[] } | null;
  const nodes = typed?.nodes ?? [];
  const highlights = frame?.highlights ?? [];
  const focus = frame?.focus ?? null;

  if (nodes.length === 0) {
    return (
      <div className="bg-surface border border-border rounded-lg p-10 text-center">
        <p className="text-muted">Empty linked list.</p>
      </div>
    );
  }

  return (
    <div className="flex items-center justify-center gap-2 min-h-[120px] overflow-x-auto px-2">
      {nodes.map((value, index) => (
        <div key={index} className="flex items-center gap-1">
          <div
            className={cn(
              "flex items-center justify-center rounded-md border px-3 py-2 text-xs font-mono font-semibold min-w-[44px] transition-all duration-200 motion-reduce:transition-none",
              focus === String(index)
                ? "bg-baby-blue-deep/30 border-baby-blue-deep text-ink"
                : highlights.includes(String(index))
                  ? "bg-baby-blue/30 border-baby-blue text-ink"
                  : "bg-surface text-ink border-border",
            )}
          >
            {value}
          </div>
          <span className="text-muted text-xs">→</span>
        </div>
      ))}
      <span className="text-muted text-xs">null</span>
    </div>
  );
}
