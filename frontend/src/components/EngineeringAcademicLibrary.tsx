"use client";

import { useEffect, useState } from "react";
import {
  SectionIcon,
  ChevronRightIcon,
} from "@/components/Icons";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Field } from "@/components/Field";
import { cn } from "@/lib/cn";

type ToolLevel = "core" | "advanced" | "expert";

interface DevTool {
  id: string;
  name: string;
  category: string;
  difficulty: ToolLevel;
  available: boolean;
  unavailable_reason: string | null;
  description: string;
}

interface EngineeringLibraryCategory {
  id: string;
  label: string;
  description: string;
  iconId: string;
}

const LIBRARY_CATEGORIES: EngineeringLibraryCategory[] = [
  {
    id: "formula-library",
    label: "Engineering Formula Library",
    description: "Core engineering formulas and equations across specializations.",
    iconId: "BlueprintIcon",
  },
  {
    id: "unit-converter",
    label: "Unit Converter",
    description: "Convert units across measurement systems used in engineering.",
    iconId: "RulerIcon",
  },
  {
    id: "problem-solver",
    label: "Engineering Problem Solver",
    description: "Step-by-step solvers for common engineering problems.",
    iconId: "BlueprintIcon",
  },
  {
    id: "technical-diagrams",
    label: "Technical Diagrams",
    description: "Schematics, blueprints, and technical drawing references.",
    iconId: "DraftingIcon",
  },
  {
    id: "cad-design",
    label: "CAD/Design Learning Resources",
    description: "Computer-aided design tutorials and modeling guides.",
    iconId: "DraftingIcon",
  },
  {
    id: "lab-reports",
    label: "Lab & Experiment Reports",
    description: "Laboratory procedures, experiment templates, and report formats.",
    iconId: "BlueprintIcon",
  },
  {
    id: "case-studies",
    label: "Engineering Case Studies",
    description: "Real-world engineering project analyses and lessons learned.",
    iconId: "CircuitIcon",
  },
];

interface EngineeringAcademicLibraryProps {
  className?: string;
}

export function EngineeringAcademicLibrary({ className }: EngineeringAcademicLibraryProps) {
  const [tools, setTools] = useState<DevTool[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        setLoading(true);
        const res = await fetch(
          `/api/tools/catalog?domain=${encodeURIComponent("engineering")}`,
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

  const filteredTools = tools.filter((t) =>
    t.name.toLowerCase().includes(search.toLowerCase()) ||
    t.category.toLowerCase().includes(search.toLowerCase()),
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
          Engineering academic library
        </h3>
        <div className="h-8 w-full animate-pulse rounded-md bg-surface-secondary" />
      </section>
    );
  }

  return (
    <section className={cn("space-y-5", className)}>
      <h3 className="font-editorial text-md font-semibold text-ink">
        Engineering academic library
      </h3>

      <p className="text-sm text-muted">
        Browse the existing engineering tool collection organized by academic
        category. All tools are read-only previews — execution is not connected.
      </p>

      <Field
        id="eng-library-search"
        label="Search library"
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
            className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/60 focus:border-blueprint focus:outline-none focus:ring-2 focus:ring-blueprint/40"
          />
        )}
      </Field>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {LIBRARY_CATEGORIES.map((category) => {
          const categoryTools = filteredTools.filter(
            (t) => t.category.toLowerCase() === category.id,
          );
          return (
            <article
              key={category.id}
              className="group rounded-xl border p-4 transition-colors hover:border-blueprint/60 hover:shadow-sm"
            >
              <div className="flex items-start justify-between gap-2 mb-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blueprint-light text-blueprint-deep">
                  <SectionIcon id={category.id} size={16} className="text-muted" />
                </div>
                <Badge
                  tone={categoryTools.length > 0 ? "neutral" : "outline"}
                >
                  {categoryTools.length}
                </Badge>
              </div>
              <h4 className="font-medium text-ink leading-snug">{category.label}</h4>
              <p className="mt-1 text-[11px] leading-relaxed text-muted line-clamp-2">
                {category.description}
              </p>

              <div className="mt-4 border-t border-border pt-3 space-y-2">
                {categoryTools.length === 0 ? (
                  <p className="text-[11px] text-muted/70 italic">
                    No tools in this category yet.
                  </p>
                ) : (
                  <>
                    {categoryTools.map((tool) => (
                      <div key={tool.id} className="space-y-2">
                        <div
                          className="flex items-center justify-between gap-2 px-2 py-1.5 rounded-lg border border-surface-secondary text-sm"
                        >
                          <div className="flex items-center gap-2 min-w-0">
                            <SectionIcon id={tool.category} size={14} className="text-muted shrink-0" />
                            <span className="font-medium text-ink truncate">{tool.name}</span>
                          </div>
                          <span
                            className={`flex h-2 w-2 items-center justify-center rounded-full border border-current text-[7px] ${
                              tool.available ? "border-success text-success" : "border-muted text-muted"
                            }`}
                          />
                        </div>
                        <p className="ml-7 text-[10px] text-muted">
                          {tool.category} · {tool.difficulty}
                          {tool.available ? "" : ` — ${tool.unavailable_reason}`}
                        </p>
                      </div>
                    ))}
                  </>
                )}
              </div>

              <div className="mt-4 border-t border-border pt-3 flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {}}
                  aria-label={`Explore ${category.label}`}
                  className="flex-1 text-xs text-blueprint-deep hover:bg-surface-secondary"
                >
                  Explore
                  <ChevronRightIcon size={12} className="ml-1" />
                </Button>
              </div>
            </article>
          );
        })}
      </div>

      <p className="text-[11px] uppercase tracking-wider text-muted/70 text-center mt-4">
        Read-only preview · tool execution not connected
      </p>
    </section>
  );
}
