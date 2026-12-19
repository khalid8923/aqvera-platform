"use client";

import { cn } from "@/lib/cn";

type CoverageStatus = "ready" | "partial" | "unavailable";

interface CoverageBadgeProps {
  status: CoverageStatus;
  label?: string;
  className?: string;
}

const STATUS_CONFIG: Record<CoverageStatus, { bg: string; text: string; dot: string; label: string }> = {
  ready: { bg: "bg-success-light", text: "text-success", dot: "bg-success-fill", label: "Ready to learn" },
  partial: { bg: "bg-orange-light", text: "text-orange-deep", dot: "bg-orange-fill-hover", label: "Partially supported" },
  unavailable: { bg: "bg-surface-secondary", text: "text-muted", dot: "bg-muted", label: "Not yet available" },
};

export function CoverageBadge({
  status,
  label,
  className,
}: CoverageBadgeProps) {
  const cfg = STATUS_CONFIG[status];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        cfg.bg,
        cfg.text,
        className,
      )}
    >
      <span
        className={cn("h-1.5 w-1.5 rounded-full", cfg.dot)}
        aria-hidden="true"
      />
      {label ?? cfg.label}
    </span>
  );
}
