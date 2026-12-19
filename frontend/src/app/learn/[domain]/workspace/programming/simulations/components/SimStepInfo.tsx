"use client";

import * as React from "react";
import { Badge } from "@/components/Badge";
import type { SimDefinition, SimFrame } from "@/lib/simulation";

interface SimStepInfoProps {
  definition: SimDefinition;
  frame: SimFrame | null;
  currentStep: number;
  totalSteps: number;
}

export function SimStepInfo({ definition, frame, currentStep, totalSteps }: SimStepInfoProps) {
  return (
    <div className="bg-card border border-border rounded-xl p-5 mb-6">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h2 className="text-lg font-semibold text-ink">{definition.label}</h2>
          <p className="text-sm text-muted">{definition.description}</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone="neutral">{definition.category}</Badge>
          <Badge tone="neutral">
            {definition.complexity.time} time · {definition.complexity.space} space
          </Badge>
        </div>
      </div>

      <div className="border-t border-border pt-4">
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-semibold text-muted uppercase tracking-wider">Current step</span>
          <span className="text-xs font-mono text-ink">
            {frame ? currentStep + 1 : "—"} / {totalSteps}
          </span>
        </div>
        {frame ? (
          <div className="bg-surface-secondary rounded-lg p-4">
            <p className="text-sm text-ink font-medium mb-1">{frame.operation}</p>
            {frame.highlights.length > 0 && (
              <p className="text-xs text-muted">
                Highlighted: {frame.highlights.join(", ")}
              </p>
            )}
            {frame.focus !== null && (
              <p className="text-xs text-muted">
                Focus: {frame.focus}
              </p>
            )}
          </div>
        ) : (
          <div className="bg-surface-secondary rounded-lg p-4 text-sm text-muted">
            No active step. Load a simulation to begin.
          </div>
        )}
      </div>
    </div>
  );
}
