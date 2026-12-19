"use client";

import { cn } from "@/lib/cn";

interface DifficultyBadgeProps {
  level: string;
  className?: string;
}

const LEVEL_CONFIG: Record<string, { label: string; bg: string; text: string }> = {
  beginner: { label: "Foundational", bg: "bg-success-light", text: "text-success" },
  intermediate: { label: "Intermediate", bg: "bg-blue-light", text: "text-blue-deep" },
  advanced: { label: "Advanced", bg: "bg-orange-light", text: "text-orange-deep" },
};

export function DifficultyBadge({ level, className }: DifficultyBadgeProps) {
  const cfg = LEVEL_CONFIG[level] ?? { label: level, bg: "bg-surface-secondary", text: "text-muted" };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        cfg.bg,
        cfg.text,
        className,
      )}
    >
      {cfg.label}
    </span>
  );
}

export function LevelPill({ level, className }: { level: string; className?: string }) {
  return <DifficultyBadge level={level} className={className} />;
}
