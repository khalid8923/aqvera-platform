"use client";

import { useEffect, useState } from "react";
import { SectionIcon, CodeIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Field } from "@/components/Field";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

type ToolLevel = "core" | "advanced" | "expert";

const LEVEL_LABEL: Record<ToolLevel, { label: string; iconId: string }> = {
  core: { label: "Core", iconId: "DnaIcon" },
  advanced: { label: "Advanced", iconId: "FlaskIcon" },
  expert: { label: "Expert", iconId: "AtomIcon" },
};

interface DevTool {
  id: string;
  name: string;
  category: string;
  difficulty: ToolLevel;
  available: boolean;
  unavailable_reason: string | null;
  description: string;
}

interface DevToolLibraryProps {
  className?: string;
}

const LEVEL_ORDER: ToolLevel[] = ["core", "advanced", "expert"];

export function DevToolLibrary({ className }: DevToolLibraryProps) {
  const [tools, setTools] = useState<DevTool[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedLevel, setSelectedLevel] = useState<ToolLevel | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        setLoading(true);
        const res = await fetch(
          `/api/tools/catalog?domain=${encodeURIComponent("programming")}`,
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
              category: String(t.category ?? "general"),
              difficulty: (String(t.difficulty ?? "core") as ToolLevel) ?? "core",
              available: Boolean(t.available ?? true),
              unavailable_reason: t.unavailable_reason ?? null,
              description: String(t.description ?? ""),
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

  const categories = Array.from(
    new Set(tools.map((t) => t.category)),
  ).sort();

  const filtered = tools.filter(
    (t) =>
      (selectedLevel === null || t.difficulty === selectedLevel) &&
      (selectedCategory === null || t.category === selectedCategory) &&
      t.name.toLowerCase().includes(search.toLowerCase()),
  );

  if (loading) {
    return (
      <section
        className={cn(
          "rounded-xl border border-slate-border bg-white p-5",
          className,
        )}
      >
        <h3 className="font-editorial text-md font-semibold text-ink mb-4">
          Developer tools
        </h3>
        <div className="h-8 w-full animate-pulse rounded-md bg-surface-secondary" />
      </section>
    );
  }

  return (
    <section className={cn("space-y-5", className)}>
      <h3 className="font-editorial text-md font-semibold text-ink">
        Developer tools
      </h3>

      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <Field
          id="dev-tool-search"
          label="Search tools"
          hint="Search by tool name, category, or description."
        >
          {({ id, "aria-describedby": describedBy }) => (
            <input
              id={id}
              aria-describedby={describedBy}
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search tools…"
              className="w-full rounded-md border border-border bg-white px-3 py-2 text-sm text-ink placeholder:text-muted/60 focus:border-slate focus:outline-none focus:ring-2 focus:ring-slate/40"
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
                  ? "bg-slate text-slate-deep border-slate"
                  : "border-border text-muted bg-white hover:bg-surface-secondary",
              )}
            >
              <SectionIcon id={level} size={14} className="shrink-0" />
              {LEVEL_LABEL[level].label}
              <span className="text-[10px] text-muted">
                {filtered.filter((t) => t.difficulty === level).length}
              </span>
            </button>
          ))}
          {categories.map((category) => (
            <button
              key={category}
              type="button"
              onClick={() =>
                setSelectedCategory(selectedCategory === category ? null : category)
              }
              className={cn(
                "flex items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-xs font-medium transition-colors",
                selectedCategory === category
                  ? "bg-slate text-slate-deep border-slate"
                  : "border-border text-muted bg-white hover:bg-surface-secondary",
              )}
            >
              <SectionIcon id={category} size={14} className="shrink-0" />
              {category.charAt(0).toUpperCase() + category.slice(1)}
              <span className="text-[10px] text-muted">
                {filtered.filter((t) => t.category === category).length}
              </span>
            </button>
          ))}
        </div>
      </div>

      {filtered.length === 0 && (
        <div className="rounded-xl border border-border bg-surface-secondary p-8 text-center">
          <p className="text-sm text-muted">No tools match the current filters.</p>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {filtered.map((tool) => (
          <article
            key={tool.id}
            className={cn(
              "group rounded-xl border p-3 transition-colors",
              tool.available
                ? "border-border bg-white hover:border-slate-deep/60 hover:shadow-sm"
                : "border-slate-light/40 bg-orange-light/20",
            )}
          >
            <div className="flex items-start justify-between gap-2 mb-2">
              <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-slate-light text-slate-deep">
                <SectionIcon id={tool.category} size={14} className="text-muted" />
              </div>
              {tool.available ? null : (
                <Badge tone="warm">{tool.unavailable_reason}</Badge>
              )}
            </div>
            <h4 className="font-medium text-ink leading-snug">{tool.name}</h4>
            <p className="mt-1 text-xs text-muted line-clamp-2">
              {tool.description || tool.category}
            </p>
            <div className="mt-2.5 flex items-center justify-between gap-2 border-t border-border pt-2">
              <span className="text-[10px] uppercase tracking-[0.1em] text-muted">
                {tool.difficulty.charAt(0).toUpperCase() +
                  tool.difficulty.slice(1)}
              </span>
              {tool.available ? (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {}}
                  aria-label={`Open ${tool.name} details`}
                  className="h-8 px-2.5 text-xs text-slate-deep hover:bg-surface-secondary"
                >
                  Open
                  <CodeIcon size={12} className="ml-1" />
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

      <p className="text-[11px] uppercase tracking-wider text-muted/70 text-center">
        Read-only preview · tool execution not connected
      </p>
    </section>
  );
}
