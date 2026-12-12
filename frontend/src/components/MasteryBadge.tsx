"use client";

import { cn } from "@/lib/cn";

interface MasteryBadgeProps {
  state: string;
  mastery?: number;
  className?: string;
}

const STATE_CONFIG: Record<string, { label: string; bg: string; text: string }> = {
  mastered: { label: "Mastered", bg: "bg-success-light", text: "text-success" },
  learning: { label: "Learning", bg: "bg-blue-light", text: "text-blue-deep" },
  introduced: { label: "Introduced", bg: "bg-surface-secondary", text: "text-muted" },
  not_started: { label: "Not started", bg: "bg-surface-secondary", text: "text-muted" },
};

export function MasteryBadge({
  state,
  mastery,
  className,
}: MasteryBadgeProps) {
  const cfg = STATE_CONFIG[state] ?? STATE_CONFIG.not_started;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        cfg.bg,
        cfg.text,
        className,
      )}
    >
      {mastery != null ? (
        <>
          <span className="font-semibold">{Math.round(mastery * 100)}%</span>
          {cfg.label}
        </>
      ) : (
        cfg.label
      )}
    </span>
  );
}
