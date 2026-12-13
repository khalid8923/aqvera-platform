"use client";

import { SectionIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface ToolCardProps {
  tool: {
    id: string;
    name: string;
    domain: string;
    category: string;
    description: string;
    difficulty: string;
    available: boolean;
  };
  onSelect: () => void;
  className?: string;
}

export function ToolCard({ tool, onSelect, className }: ToolCardProps) {
  return (
    <article
      className={cn(
        "group rounded-xl border border-border bg-white p-4 transition-colors hover:border-blue-deep/60 hover:shadow-sm cursor-pointer",
        className,
      )}
      onClick={onSelect}
      role="button"
      tabIndex={0}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          void onSelect();
        }
      }}
    >
      <div className="flex items-start justify-between gap-3 mb-2.5">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-light text-blue-deep">
          <SectionIcon id={tool.domain} size={16} />
        </div>
          <Badge tone={tool.difficulty === "expert" ? "warm" : "neutral"}>
          {tool.difficulty.charAt(0).toUpperCase() + tool.difficulty.slice(1)}
        </Badge>
      </div>

      <h3 className="font-medium text-ink leading-snug group-hover:text-blue-deep">{tool.name}</h3>
      <p className="mt-1.5 text-xs text-muted line-clamp-2">{tool.description}</p>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-2.5">
        <span className="text-[10px] uppercase tracking-[0.1em] text-muted">
          {tool.domain.charAt(0).toUpperCase() + tool.domain.slice(1)}
        </span>
        <span className="text-[10px] uppercase tracking-[0.1em] text-muted">
          {tool.category}
        </span>
        {!tool.available ? (
          <Badge tone="warm">Unavailable</Badge>
        ) : null}
      </div>

      <div className="mt-3.5 flex items-center gap-2 border-t border-border pt-2">
        <span className="text-[10px] font-semibold text-muted uppercase tracking-tighter">
          Input → Output
        </span>
        <div className="ml-auto flex items-center gap-1">
          <span className="text-[10px] text-muted">Enter values</span>
          <span className="text-xs text-muted">→</span>
          <span className="text-[10px] text-muted">View result</span>
        </div>
      </div>
    </article>
  );
}
