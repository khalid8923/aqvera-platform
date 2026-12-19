"use client";

import { cn } from "@/lib/cn";

interface CategoryFilterProps {
  domains: Array<{ id: string; label: string; count: number }>;
  selectedDomain: string | null;
  onSelectDomain: (id: string | null) => void;
  className?: string;
}

export function CategoryFilter({
  domains,
  selectedDomain,
  onSelectDomain,
  className,
}: CategoryFilterProps) {
  return (
    <div className={cn("flex flex-wrap gap-2", className)}>
      <button
        type="button"
        onClick={() => onSelectDomain(null)}
        className={cn(
          "inline-flex items-center gap-2 rounded-md border px-3 py-1.5 text-sm font-medium transition-colors",
          selectedDomain === null
            ? "bg-orange-fill text-white border-orange"
            : "border-border text-muted bg-surface hover:bg-surface-secondary",
        )}
      >
        All domains
      </button>
      {domains.map((domain) => (
        <button
          key={domain.id}
          type="button"
          onClick={() => onSelectDomain(domain.id)}
          className={cn(
            "inline-flex items-center gap-2 rounded-md border px-3 py-1.5 text-sm font-medium transition-colors",
            selectedDomain === domain.id
              ? "bg-orange-fill text-white border-orange"
              : "border-border text-muted bg-surface hover:bg-surface-secondary",
          )}
        >
          {domain.label}
          <span className="text-[10px] text-muted">{domain.count}</span>
        </button>
      ))}
    </div>
  );
}
