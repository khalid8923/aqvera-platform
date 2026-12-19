"use client";

import { SparkIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { cn } from "@/lib/cn";

interface TutorEmptyStateProps {
  className?: string;
}

const SUGGESTED = [
  "Solve a quadratic equation step by step",
  "Explain Newton's second law with a diagram",
  "Compare prokaryotic and eukaryotic cells",
  "Plot a normal distribution curve",
];

export function TutorEmptyState({ className }: TutorEmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-5 h-full px-5 py-12 sm:px-6 text-center",
        className,
      )}
    >
      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-blue-light text-blue-deep">
        <SparkIcon size={24} />
      </div>

      <div className="space-y-1.5">
        <h2 className="font-editorial text-xl font-semibold text-ink">Start a new conversation</h2>
        <p className="text-sm leading-relaxed text-muted max-w-xs">
          Ask the AI Tutor to explain a concept, solve a problem, or generate a study aid.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-xs">
        {SUGGESTED.map((prompt, index) => (
          <Button
            key={index}
            variant="ghost"
            size="sm"
            onClick={() => {}}
            className="w-full text-left text-sm leading-snug text-ink hover:bg-surface-secondary"
          >
            <SparkIcon size={14} className="mr-2 shrink-0 text-muted" />
            {prompt}
          </Button>
        ))}
      </div>

      <p className="mt-4 text-[11px] uppercase tracking-wider text-muted/70">
        Sample preview · illustrative only
      </p>
    </div>
  );
}
