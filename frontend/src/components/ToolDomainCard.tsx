"use client";

import Link from "next/link";
import { SectionIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface ToolDomainCardProps {
  id: string;
  label: string;
  count: number;
  description: string;
  onSelect?: () => void;
  selected?: boolean;
}

export function ToolDomainCard({
  id,
  label,
  count,
  description,
  onSelect,
  selected = false,
}: ToolDomainCardProps) {
  return (
    <Link
      href="#"
      onClick={(event) => {
        event.preventDefault();
        void onSelect?.();
      }}
      aria-label={`Explore ${label} tools`}
      className={cn(
        "group block rounded-xl border p-4 transition-colors",
        selected
          ? "bg-orange-light border-orange text-ink"
          : "border-border bg-white text-ink hover:border-blue-deep/60 hover:shadow-sm",
      )}
    >
      <div className="flex items-center justify-between gap-3 mb-2">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg">
          <SectionIcon id={id} size={18} className="text-muted" />
        </div>
        <Badge tone={selected ? "neutral" : "outline"}>
          {count}
        </Badge>
      </div>
      <h3 className="font-editorial text-base font-semibold text-ink group-hover:text-ink">{label}</h3>
      <p className="mt-1 line-clamp-2 text-sm leading-relaxed text-muted">{description}</p>
    </Link>
  );
}
