"use client";

import { ToolCard } from "@/components/ToolCard";
import { cn } from "@/lib/cn";

interface ToolListProps {
  tools: Array<{
    id: string;
    name: string;
    domain: string;
    category: string;
    description: string;
    difficulty: string;
    available: boolean;
  }>;
  onSelectTool: (tool: { id: string }) => void;
  className?: string;
}

export function ToolList({ tools, onSelectTool, className }: ToolListProps) {
  return (
    <div
      className={cn(
        "grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4",
        className,
      )}
    >
      {tools.map((tool) => (
        <ToolCard
          key={tool.id}
          tool={tool}
          onSelect={() => void onSelectTool(tool)}
        />
      ))}
      {tools.length === 0 && (
        <div className="col-span-3 rounded-xl border border-border bg-surface-secondary p-8 text-center">
          <p className="text-sm text-muted">No tools match the current filters.</p>
        </div>
      )}
    </div>
  );
}
