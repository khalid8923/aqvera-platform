"use client";

import { ChevronLeftIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface LibraryHeaderProps {
  title: string;
  description: string;
  toolCount: number;
  onBack?: () => void;
  className?: string;
}

export function LibraryHeader({
  title,
  description,
  toolCount,
  onBack,
  className,
}: LibraryHeaderProps) {
  return (
    <div className={cn("border-b border-border bg-surface px-5 py-4 sm:px-6 sticky top-0 z-10", className)}>
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-center gap-3">
          {onBack ? (
            <Button variant="ghost" size="icon" onClick={onBack} aria-label="Back to AI tutor" className="h-9 w-9 shrink-0">
              <ChevronLeftIcon size={17} />
            </Button>
          ) : null}
          <div className="min-w-0">
            <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">
              Academic Tools Library
            </p>
            <h1 className="font-editorial text-lg font-semibold text-ink">{title}</h1>
          </div>
        </div>
        <div className="flex items-center gap-3 text-sm">
          <span className="font-medium text-ink">{toolCount}</span>
          <span className="text-muted">registered tools</span>
          <Badge tone="neutral">Sample inventory</Badge>
        </div>
      </div>
      <p className="mt-3 text-sm leading-relaxed text-muted">{description}</p>
    </div>
  );
}
