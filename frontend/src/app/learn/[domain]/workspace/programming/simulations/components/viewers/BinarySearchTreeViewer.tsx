"use client";

import * as React from "react";
import { cn } from "@/lib/cn";
import type { BSTNode } from "@/lib/simulation/data-structures/binary-search-trees";
import { bstLayout } from "./layout";
import type { SimFrame } from "@/lib/simulation";

interface BinarySearchTreeViewerProps {
  state: unknown;
  frame: SimFrame | null;
}

export function BinarySearchTreeViewer({ state, frame }: BinarySearchTreeViewerProps) {
  const typed = state as { root: BSTNode | null; lastValue?: number | null } | null;
  const root = typed?.root ?? null;
  const highlights = frame?.highlights ?? [];
  const focus = frame?.focus ?? null;

  if (!root) {
    return (
      <div className="bg-surface border border-border rounded-lg p-10 text-center flex flex-col items-center justify-center min-h-[200px]">
        <p className="text-muted">Empty binary search tree.</p>
      </div>
    );
  }

  const { positions, edges } = bstLayout(root);
  const maxX = Math.max(...Array.from(positions.values()).map((p) => p.x), 300);
  const maxY = Math.max(...Array.from(positions.values()).map((p) => p.y), 80);
  const nodeRadius = 20;

  const isHighlighted = (id: string) => highlights.includes(id) || focus === id;

  // Collect nodes with their values keyed by layout id.
  const nodeById = new Map<string, number>();
  const collect = (node: BSTNode | null, id: string | null) => {
    if (!node) return;
    if (id) nodeById.set(id, node.value);
    collect(node.left, id);
    collect(node.right, id);
  };
  collect(root, null);

  return (
    <div className="flex items-center justify-center min-h-[240px] relative w-full">
      <svg
        width="100%"
        height="240"
        viewBox={`0 0 ${maxX + 60} ${maxY + 60}`}
        preserveAspectRatio="xMidYMid meet"
        className="w-full max-w-[700px]"
      >
        <defs>
          <marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="2" orient="auto">
            <path d="M0 0 L6 2 L0 4 Z" fill="currentColor" />
          </marker>
        </defs>
        {edges.map(({ from, to }) => {
          const fromPos = positions.get(from);
          const toPos = positions.get(to);
          if (!fromPos || !toPos) return null;
          return (
            <line
              key={`e-${from}-${to}`}
              x1={fromPos.x}
              y1={fromPos.y}
              x2={toPos.x}
              y2={toPos.y - nodeRadius}
              stroke={cn("border", isHighlighted(from) || isHighlighted(to) ? "baby-blue" : "border-border/60")}
              strokeWidth={isHighlighted(from) || isHighlighted(to) ? 2 : 1}
              markerEnd="url(#arrow)"
            />
          );
        })}
        {Array.from(positions.entries()).map(([id, pos]) => {
          const value = nodeById.get(id);
          if (value === undefined) return null;
          const hi = isHighlighted(id);
          return (
            <g key={id}>
              <circle
                cx={pos.x}
                cy={pos.y}
                r={nodeRadius}
                className={cn(
                  hi ? "fill-baby-blue/30 stroke-baby-blue stroke-2" : "fill-surface stroke-border",
                  "transition-all duration-200 motion-reduce:transition-none",
                )}
              />
              <text
                x={pos.x}
                y={pos.y + 4}
                textAnchor="middle"
                fill={cn(hi ? "text-baby-blue-text" : "text-ink", "font-mono text-xs font-semibold")}
                pointerEvents="none"
              >
                {value}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
