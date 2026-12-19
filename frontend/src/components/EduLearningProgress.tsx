"use client";

import { cn } from "@/lib/cn";
import { Badge } from "@/components/Badge";

interface EduLearningProgressProps {
  value: number;
  label?: string;
  className?: string;
}

export function EduLearningProgress({ value, label, className }: EduLearningProgressProps) {
  return (
    <div className={cn("space-y-2", className)}>
      <div className="flex items-center justify-between text-xs font-medium text-ink">
        <span>{label ?? "Progress"}</span>
        <span>{Math.round(value)}%</span>
      </div>
      <div className="h-2 w-full rounded-full bg-surface-secondary overflow-hidden">
        <div
          className="h-full bg-blue-fill transition-all duration-500"
          style={{ width: `${Math.min(Math.max(value, 0), 100)}%` }}
        />
      </div>
    </div>
  );
}

interface EduProgressBadgeProps {
  value: number;
  className?: string;
}

export function EduProgressBadge({ value, className }: EduProgressBadgeProps) {
  const tone = value >= 100 ? "neutral" : value >= 50 ? "neutral" : "outline";
  return (
    <Badge
      tone={tone}
      className={cn(
        "px-2.5 py-1 text-xs font-medium",
        value >= 100 ? "bg-success-fill text-success-text" : "",
        className,
      )}
    >
      {Math.round(value)}% complete
    </Badge>
  );
}
