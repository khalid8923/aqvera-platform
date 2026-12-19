"use client";

import * as React from "react";
import { cn } from "@/lib/cn";
import type { SimFrame } from "@/lib/simulation";

interface GraphViewerProps {
  state: unknown;
  frame: SimFrame | null;
}

export function GraphViewer({ state, frame }: GraphViewerProps) {
  const typed = state as { nodes?: string[]; edges?: Array<{ source: string; target: string }> } | null;
  const nodes = typed?.nodes ?? [];
  const edges = typed?.edges ?? [];
  const highlights = frame?.highlights ?? [];
  const focus = frame?.focus ?? null;

  if (nodes.length === 0) {
    return (
      <div className="bg-surface border border-border rounded-lg p-10 text-center flex flex-col items-center justify-center min-h-[200px]">
        <p className="text-muted">Empty graph.</p>
      </div>
    );
  }

  const centerX = 300;
  const centerY = 160;
  const radius = Math.min(220, Math.max(120, nodes.length * 34));
  const positions = new Map<string, { x: number; y: number }>();
  nodes.forEach((node, index) => {
    const angle = (index / nodes.length) * 2 * Math.PI - Math.PI / 2;
    positions.set(node, {
      x: centerX + radius * Math.cos(angle),
      y: centerY + radius * Math.sin(angle),
    });
  });

  const isNodeHighlighted = (name: string) => highlights.includes(name) || focus === name;
  const isEdgeHighlighted = (source: string, target: string) =>
    highlights.includes(`${source}-${target}`) || highlights.includes(`${target}-${source}`);

  return (
    <div className="flex items-center justify-center min-h-[260px] relative w-full">
      <svg
        width="100%"
        height="260"
        viewBox="0 0 600 320"
        preserveAspectRatio="xMidYMid meet"
        className="w-full max-w-[640px]"
      >
        <defs>
          <marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="2" orient="auto">
            <path d="M0 0 L6 2 L0 4 Z" fill="currentColor" />
          </marker>
        </defs>
        {edges.map(({ source, target }) => {
          const a = positions.get(source);
          const b = positions.get(target);
          if (!a || !b) return null;
          const hi = isEdgeHighlighted(source, target);
          return (
            <line
              key={`e-${source}-${target}`}
              x1={a.x}
              y1={a.y}
              x2={b.x}
              y2={b.y}
              stroke={cn("border", hi ? "baby-blue" : "border-border/60")}
              strokeWidth={hi ? 2.5 : 1.5}
              markerEnd="url(#arrow)"
            />
          );
        })}
        {nodes.map((name) => {
          const pos = positions.get(name)!;
          const hi = isNodeHighlighted(name);
          return (
            <g key={name}>
              <circle
                cx={pos.x}
                cy={pos.y}
                r={18}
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
                {name}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
