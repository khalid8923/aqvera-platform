"use client";

import { useEffect, useState } from "react";
import { SectionIcon, ChevronRightIcon } from "@/components/Icons";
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

interface FormulaCategory {
  id: string;
  label: string;
  description: string;
  iconId: string;
}

const FORMULA_CATEGORIES: FormulaCategory[] = [
  {
    id: "atomic-structure",
    label: "Atomic Structure & Periodicity",
    description: "Atomic masses, electron configurations, periodic trends.",
    iconId: "MoleculeIcon",
  },
  {
    id: "formulas-composition",
    label: "Formulas & Composition",
    description: "Chemical formula parsing, molar mass, mass percent, empirical and molecular formulas.",
    iconId: "BeakerIcon",
  },
  {
    id: "stoichiometry",
    label: "Stoichiometry",
    description: "Equation balancing, mole ratios, limiting reactants, percent yield, gas stoichiometry.",
    iconId: "ReactionIcon",
  },
  {
    id: "solutions",
    label: "Solutions & Concentration",
    description: "Molarity, dilution, concentration unit conversion.",
    iconId: "ReactionIcon",
  },
  {
    id: "acid-base",
    label: "Acid–Base & Equilibrium",
    description: "pH/pOH, buffers, titration, Ksp, ICE tables.",
    iconId: "ReactionIcon",
  },
  {
    id: "thermochemistry",
    label: "Thermochemistry",
    description: "Calorimetry, enthalpy, entropy, Gibbs free energy, Clausius–Clapeyron.",
    iconId: "MoleculeIcon",
  },
  {
    id: "kinetics",
    label: "Kinetics",
    description: "Reaction orders, rate laws, Arrhenius equation, half-life.",
    iconId: "ReactionIcon",
  },
  {
    id: "electrochemistry",
    label: "Electrochemistry",
    description: "Oxidation states, Nernst equation, electrolysis, electrochemical cells.",
    iconId: "MoleculeIcon",
  },
  {
    id: "structure-bonding",
    label: "Structure & Bonding",
    description: "VSEPR geometry, crystal field stabilization, Lewis structures.",
    iconId: "MoleculeIcon",
  },
  {
    id: "spectroscopy",
    label: "Spectroscopy",
    description: "IR frequency, NMR shift & multiplicity, hydrogen spectra, isotope pattern.",
    iconId: "PeriodicTableIcon",
  },
];

interface ChemistryFormulaLibraryProps {
  className?: string;
}

export function ChemistryFormulaLibrary({ className }: ChemistryFormulaLibraryProps) {
  const [tools, setTools] = useState<DevTool[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        setLoading(true);
        const res = await fetch(
          `/api/tools/catalog?domain=${encodeURIComponent("chemistry")}`,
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

  const filteredTools = tools.filter(
    (t) =>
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
          Formula & reaction library
        </h3>
        <div className="h-8 w-full animate-pulse rounded-md bg-surface-secondary" />
      </section>
    );
  }

  return (
    <section className={cn("space-y-5", className)}>
      <h3 className="font-editorial text-md font-semibold text-ink">
        Formula & reaction library
      </h3>

      <p className="text-sm text-muted">
        Browse chemical formulas, laws, constants, and worked examples organized
        by branch, connected to their existing computational tools.
      </p>

      <Field
        id="chemistry-library-search"
        label="Search formulas"
        hint="Search by formula name, law, or branch."
      >
        {({ id, "aria-describedby": describedBy }) => (
          <input
            id={id}
            aria-describedby={describedBy}
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search formulas…"
            className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/60 focus:border-chemistry focus:outline-none focus:ring-2 focus:ring-chemistry/40"
          />
        )}
      </Field>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {FORMULA_CATEGORIES.map((category) => {
          const categoryTools = filteredTools.filter(
            (t) => t.category.toLowerCase() === category.id,
          );
          return (
            <article
              key={category.id}
              className="group rounded-xl border p-4 transition-colors hover:border-chemistry/60 hover:shadow-sm"
            >
              <div className="flex items-start justify-between gap-2 mb-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-chemistry-light text-chemistry-deep">
                  <SectionIcon id={category.id} size={16} className="text-muted" />
                </div>
                <Badge
                  tone={categoryTools.length > 0 ? "neutral" : "outline"}
                >
                  {categoryTools.length}
                </Badge>
              </div>
              <h4 className="font-medium text-ink leading-snug">
                {category.label}
              </h4>
              <p className="mt-1 text-[11px] leading-relaxed text-muted line-clamp-2">
                {category.description}
              </p>

              <div className="mt-4 border-t border-chemistry-grid/40 pt-3 space-y-2">
                {categoryTools.length === 0 ? (
                  <p className="text-[11px] text-muted/70 italic">
                    No formulas in this branch yet.
                  </p>
                ) : (
                  categoryTools.map((tool) => (
                    <div
                      key={tool.id}
                      className="space-y-1"
                    >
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
                  ))
                )}
              </div>

              <div className="mt-4 border-t border-chemistry-grid/40 pt-3 flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {}}
                  aria-label={`Explore ${category.label}`}
                  className="flex-1 text-xs text-chemistry-deep hover:bg-surface-secondary"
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
