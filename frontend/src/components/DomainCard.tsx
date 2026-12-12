"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import type { ReactElement } from "react";
import {
  BookIcon,
  CalculatorIcon,
  CodeIcon,
  DnaIcon,
  FlaskIcon,
  AtomIcon,
  ChartIcon,
  CoinsIcon,
  CompassIcon,
  GlobeIcon,
  SectionIcon,
  SettingsIcon,
  type IconProps,
} from "@/components/Icons";
import { CoverageBadge } from "@/components/CoverageBadge";
import type { DomainCoverage } from "@/lib/api";

type DomainIconProps = { id: string; className?: string };
function DomainIcon({ id, className }: DomainIconProps) {
  const Map: Record<string, (p: IconProps) => ReactElement> = {
    mathematics: CalculatorIcon,
    programming: CodeIcon,
    statistics: ChartIcon,
    physics: AtomIcon,
    chemistry: FlaskIcon,
    biology: DnaIcon,
    engineering: SettingsIcon,
    economics_business_finance: CoinsIcon,
    earth_environmental_sciences: GlobeIcon,
    linguistics_language_sciences: BookIcon,
  };
  const Comp = Map[id] ?? CompassIcon;
  return <Comp className={cn("shrink-0 text-muted", className)} />;
}

interface DomainCardProps {
  domain: DomainCoverage;
  onSelect?: () => void;
}

export function DomainCard({ domain, onSelect }: DomainCardProps) {
  const status: "ready" | "partial" | "unavailable" = domain.is_complete
    ? "ready"
    : domain.total_concepts > 0 || domain.total_chunks > 0
      ? "partial"
      : "unavailable";

  return (
    <Link
      href={`/learn/${domain.key}`}
      onClick={onSelect ? () => onSelect() : undefined}
      aria-label={`Explore ${domain.label}`}
      className={cn(
        "group flex flex-col gap-3 rounded-xl border border-border bg-white p-5 transition-colors hover:border-blue-deep/60 hover:shadow-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue",
      )}
    >
      <div className="flex items-center justify-between gap-3">
        <DomainIcon id={domain.key} className="text-muted" />
        <CoverageBadge status={status} />
      </div>

      <h3 className="font-editorial text-lg font-semibold text-ink group-hover:text-ink">
        {domain.label}
      </h3>
      {domain.description ? (
        <p className="mt-1 line-clamp-2 text-sm leading-relaxed text-muted">
          {domain.description}
        </p>
      ) : null}

      <div className="mt-auto flex items-center justify-between gap-3 border-t border-border pt-3">
        <div className="flex items-center gap-1 text-xs text-muted">
          <span className="font-medium">{domain.total_concepts}</span>
          <span>concepts</span>
        </div>
        <div className="flex items-center gap-1 text-xs text-muted">
          <span className="font-medium">{domain.verified_sources}</span>
          <span>verified sources</span>
        </div>
      </div>
    </Link>
  );
}
