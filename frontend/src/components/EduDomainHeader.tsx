"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import { ArrowRightIcon, ChevronRightIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import type { DomainDetail } from "@/lib/api";

interface EduDomainHeaderProps {
  domain: DomainDetail;
  status?: "ready" | "partial" | "unavailable";
  className?: string;
}

export function EduDomainHeader({
  domain,
  status,
  className,
}: EduDomainHeaderProps) {
  const statusConfig: Record<string, { bg: string; text: string; dot: string; label: string }> = {
    ready: { bg: "bg-success-light", text: "text-success", dot: "bg-success-fill", label: "Ready to learn" },
    partial: { bg: "bg-orange-light", text: "text-orange-deep", dot: "bg-orange-fill-hover", label: "Partially supported" },
    unavailable: { bg: "bg-surface-secondary", text: "text-muted", dot: "bg-muted", label: "Not yet available" },
  };

  const cfg = status ? statusConfig[status] : null;

  return (
    <header className={cn("mb-8 border-b border-border pb-6", className)}>
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div className="min-w-0">
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.14em] text-ink">
            Domain overview
          </p>
          <h1 className="font-editorial text-3xl font-semibold leading-tight tracking-tight text-ink md:text-4xl">
            {domain.label}
          </h1>
          {domain.description && (
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-muted md:text-base">
              {domain.description}
            </p>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {cfg && (
            <span
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
                cfg.bg,
                cfg.text,
              )}
            >
              <span
                className={cn("h-1.5 w-1.5 rounded-full", cfg.dot)}
                aria-hidden="true"
              />
              {cfg.label}
            </span>
          )}
          <Link
            href={`/learn/${domain.key}/paths`}
            className="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface px-4 py-2 text-sm font-medium text-ink transition-colors hover:bg-surface hover:border-blue/40"
          >
            <ArrowRightIcon size={14} className="shrink-0" />
            Learning paths
            <ChevronRightIcon size={12} className="ml-1 shrink-0" />
          </Link>
        </div>
      </div>
    </header>
  );
}
