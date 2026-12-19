"use client";

import { useEffect, useState } from "react";
import { DnaIcon, SectionIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Field } from "@/components/Field";
import { cn } from "@/lib/cn";

type ToolLevel = "core" | "advanced" | "expert";

const LEVEL_LABEL: Record<ToolLevel, { label: string; icon: string }> = {
  core: { label: "Core", icon: "DnaIcon" },
  advanced: { label: "Advanced", icon: "FlaskIcon" },
  expert: { label: "Expert", icon: "AtomIcon" },
};

interface BioTool {
  id: string;
  name: string;
  category: string;
  difficulty: ToolLevel;
  available: boolean;
  unavailable_reason: string | null;
}

interface BioToolLibraryProps {
  className?: string;
}

const LEVEL_ORDER: ToolLevel[] = ["core", "advanced", "expert"];

export function BioToolLibrary({ className }: BioToolLibraryProps) {
  const [tools, setTools] = useState<BioTool[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedLevel, setSelectedLevel] = useState<ToolLevel | null>(null);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        setLoading(true);
        const res = await fetch(
          `/api/tools/catalog?domain=${encodeURIComponent("biology")}`,
        );
        if (!res.ok) {
          if (!cancelled) {
            setTools([]);
            setLoading(false);
          }
          return;
        }
        const data = await res.json();
        const list = Array.isArray(data?.tools) ? data.tools : [];
        if (!cancelled) {
          setTools(
            list.map((t: Record<string, unknown>) => ({
              id: String(t.id ?? ""),
              name: String(t.name ?? ""),
              category: String(t.category ?? ""),
              difficulty: (String(t.difficulty ?? "core") as ToolLevel) ?? "core",
              available: Boolean(t.available ?? true),
              unavailable_reason:
                t.unavailable_reason ?? null,
            })),
          );
          setLoading(false);
        }
      } catch {
        if (!cancelled) {
          setTools([]);
          setLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = tools.filter(
    (t) =>
      (selectedLevel === null || t.difficulty === selectedLevel) &&
      t.name.toLowerCase().includes(search.toLowerCase()),
  );

  const byLevel = LEVEL_ORDER.reduce<Record<ToolLevel, BioTool[]>>(
    (acc, level) => {
      acc[level] = filtered.filter((t) => t.difficulty === level);
      return acc;
    },
    { core: [], advanced: [], expert: [] },
  );

  if (loading) {
    return (
      <section
        className={cn(
          "rounded-xl border border-border bg-surface p-5",
          className,
        )}
      >
        <h3 className="font-editorial text-md font-semibold text-ink mb-4">
          Biology tools
        </h3>
        <div className="h-8 w-full animate-pulse rounded-md bg-surface-secondary" />
      </section>
    );
  }

  return (
    <section className={cn("space-y-5", className)}>
      <h3 className="font-editorial text-md font-semibold text-ink">
        Biology tools
      </h3>

      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <Field
          id="bio-tool-search"
          label="Search tools"
          hint="Search by tool name or category."
        >
          {({ id, "aria-describedby": describedBy }) => (
            <input
              id={id}
              aria-describedby={describedBy}
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search tools…"
              className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/60 focus:border-green focus:outline-none focus:ring-2 focus:ring-green/40"
            />
          )}
        </Field>
        <div className="flex flex-wrap gap-2 sm:flex-1 sm:justify-end">
          {LEVEL_ORDER.map((level) => (
            <button
              key={level}
              type="button"
              onClick={() =>
                setSelectedLevel(selectedLevel === level ? null : level)
              }
              className={cn(
                "flex items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-xs font-medium transition-colors",
                selectedLevel === level
                  ? "bg-green text-green-deep border-green"
                  : "border-border text-muted bg-surface hover:bg-surface-secondary",
              )}
            >
              <SectionIcon id={level} size={14} className="shrink-0" />
              {LEVEL_LABEL[level].label}
              <span className="text-[10px] text-muted">
                {byLevel[level].length}
              </span>
            </button>
          ))}
        </div>
      </div>

      {LEVEL_ORDER.map((level) => {
        const levelTools = byLevel[level];
        if (levelTools.length === 0) return null;
        return (
          <section key={level} className="space-y-3">
            <div className="flex items-center gap-2 border-b border-border pb-2">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-green-light text-green-deep">
                <SectionIcon id={level} size={16} />
              </div>
              <div>
                <h4 className="font-medium text-ink">{LEVEL_LABEL[level].label}</h4>
                <p className="text-xs text-muted">
                  {levelTools.length} tool{levelTools.length !== 1 ? "s" : ""}
                </p>
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {levelTools.map((tool) => (
                <article
                  key={tool.id}
                  className={cn(
                    "group rounded-xl border p-3 transition-colors",
                    tool.available
                      ? "border-border bg-surface hover:border-green-deep/60 hover:shadow-sm"
                      : "border-green-light/40 bg-orange-light/20",
                  )}
                >
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg">
                      <SectionIcon id={tool.difficulty} size={14} className="text-muted" />
                    </div>
                    {tool.available ? null : (
                      <Badge tone="warm">{tool.unavailable_reason}</Badge>
                    )}
                  </div>
                  <h4 className="font-medium text-ink leading-snug">{tool.name}</h4>
                  <p className="mt-1 text-xs text-muted line-clamp-2">
                    {tool.category}
                  </p>
                  <div className="mt-2.5 flex items-center justify-between gap-2 border-t border-border pt-2">
                    <span className="text-[10px] uppercase tracking-[0.1em] text-muted">
                      {tool.difficulty.charAt(0).toUpperCase() + tool.difficulty.slice(1)}
                    </span>
                    {tool.available ? (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => {}}
                        aria-label={`Open ${tool.name} details`}
                        className="h-8 px-2.5 text-xs text-green-deep hover:bg-surface-secondary"
                      >
                        Open
                        <DnaIcon size={12} className="ml-1" />
                      </Button>
                    ) : (
                      <span className="text-[10px] text-orange-deep">
                        Unavailable
                      </span>
                    )}
                  </div>
                </article>
              ))}
            </div>
          </section>
        )}
      )}
    </section>
  );
}
