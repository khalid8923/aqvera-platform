"use client";

import { SectionIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

type ChemistryPath = {
  id: string;
  label: string;
  description: string;
  iconId: string;
  level: "foundation" | "intermediate" | "advanced";
  toolCount: number;
};

const CHEMISTRY_PATHS: ChemistryPath[] = [
  {
    id: "atomic-structure-periodicity",
    label: "Atomic Structure & Periodicity",
    description: "Interactive Periodic Table, Electron Configuration Explorer, Periodic Trends Visualizer.",
    iconId: "MoleculeIcon",
    level: "foundation",
    toolCount: 3,
  },
  {
    id: "chemical-formulas-composition",
    label: "Chemical Formulas & Composition",
    description: "Chemical Formula Parser, Molar Mass Calculator.",
    iconId: "BeakerIcon",
    level: "foundation",
    toolCount: 2,
  },
  {
    id: "chemical-reactions-stoichiometry",
    label: "Chemical Reactions & Stoichiometry",
    description: "Chemical Equation Balancer, Stoichiometry Calculator, Limiting Reagent Calculator, Reaction Yield Calculator.",
    iconId: "ReactionIcon",
    level: "foundation",
    toolCount: 4,
  },
  {
    id: "solutions-acid-base",
    label: "Solutions & Acid–Base Chemistry",
    description: "Solution Concentration Lab, pH and pOH Calculator, Acid–Base Titration Lab, Buffer and Titration Workspace.",
    iconId: "ReactionIcon",
    level: "foundation",
    toolCount: 4,
  },
  {
    id: "molecular-structure-bonding",
    label: "Molecular Structure & Bonding",
    description: "Lewis Structure Builder, VSEPR Molecular Geometry Explorer, Bond Polarity Analyzer, Intermolecular Forces Explorer, Molecular Orbital Diagram Lab.",
    iconId: "MoleculeIcon",
    level: "intermediate",
    toolCount: 5,
  },
  {
    id: "gases-thermodynamics",
    label: "Gases & Thermodynamics",
    description: "Gas Laws Calculator, Calorimetry and Enthalpy Lab, Gibbs Free Energy and Entropy Lab, Chemical Phase Diagram Explorer.",
    iconId: "MoleculeIcon",
    level: "intermediate",
    toolCount: 4,
  },
  {
    id: "chemical-equilibrium-kinetics",
    label: "Chemical Equilibrium & Kinetics",
    description: "Chemical Equilibrium ICE Table, Kc/Kp/Reaction Quotient Lab, Le Chatelier Simulator, Chemical Kinetics Workspace, Arrhenius Equation Lab, Multi-Equilibrium Solver.",
    iconId: "ReactionIcon",
    level: "intermediate",
    toolCount: 6,
  },
  {
    id: "redox-electrochemistry",
    label: "Redox & Electrochemistry",
    description: "Oxidation State Analyzer, Redox Reaction Balancer, Electrochemical Cell Simulator, Solubility and Ksp Calculator, Electrolysis Calculator.",
    iconId: "MoleculeIcon",
    level: "advanced",
    toolCount: 5,
  },
  {
    id: "organic-chemistry",
    label: "Organic Chemistry",
    description: "Organic Functional Group Explorer, Isomer Explorer, Reaction Coordinate and Mechanism Visualizer, Organic Reaction Mechanism Workspace.",
    iconId: "MoleculeIcon",
    level: "advanced",
    toolCount: 4,
  },
  {
    id: "analytical-experimental-chemistry",
    label: "Analytical & Experimental Chemistry",
    description: "Spectroscopy Learning Workspace, Virtual Chemistry Lab, Experimental Chemistry Data Analyzer.",
    iconId: "PeriodicTableIcon",
    level: "advanced",
    toolCount: 3,
  },
];

const LEVEL_TONE: Record<string, "neutral" | "warm" | "outline" | "baby-blue"> = {
  foundation: "neutral",
  intermediate: "baby-blue",
  advanced: "neutral",
};

const LEVEL_CLASS: Record<string, string> = {
  foundation: "bg-chemistry-fill text-white border-chemistry",
  intermediate: "bg-baby-blue text-baby-blue-text border-baby-blue/40",
  advanced: "bg-violet-fill text-white border-violet",
};

interface ChemistryLearningPathsProps {
  className?: string;
  onSelectPath: (id: string) => void;
  selectedPath?: string | null;
}

export function ChemistryLearningPaths({
  className,
  onSelectPath,
  selectedPath,
}: ChemistryLearningPathsProps) {
  return (
    <section className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between gap-3 mb-2">
        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-chemistry-deep">
          Chemistry learning paths
        </span>
        <Badge tone="neutral">{CHEMISTRY_PATHS.length} paths</Badge>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {CHEMISTRY_PATHS.map((path) => {
          const isSelected = selectedPath === path.id;
          return (
            <button
              key={path.id}
              type="button"
              onClick={() => void onSelectPath(path.id)}
              aria-pressed={isSelected}
              className={cn(
                "group relative flex flex-col items-start justify-between rounded-xl border p-4 transition-colors cursor-pointer",
                isSelected
                  ? "border-chemistry bg-chemistry-light/30"
                  : "border-border bg-surface hover:border-chemistry/60 hover:shadow-sm",
              )}
            >
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg">
                <SectionIcon id={path.iconId} size={18} className="text-chemistry-deep" />
              </div>
              <div className="mt-3 flex-1 min-w-0">
                <h4 className="font-medium text-ink leading-snug group-hover:text-chemistry-deep">
                  {path.label}
                </h4>
                <p className="mt-1 text-[11px] leading-relaxed text-muted line-clamp-2">
                  {path.description}
                </p>
              </div>
              <div className="mt-3 w-full flex items-center justify-between gap-2">
                <Badge
                  tone={LEVEL_TONE[path.level]}
                  className={cn(
                    LEVEL_CLASS[path.level],
                    isSelected ? "bg-chemistry-fill text-white border-chemistry" : "",
                  )}
                >
                  {path.level.charAt(0).toUpperCase() + path.level.slice(1)}
                </Badge>
                <div className="w-px h-5 bg-border/40" aria-hidden="true" />
                <span className="text-[10px] uppercase tracking-tighter text-muted">
                  {path.toolCount} tools
                </span>
              </div>
            </button>
          );
        })}
      </div>

      <p className="text-[11px] uppercase tracking-wider text-muted/70 text-center mt-3">
        Select a path to begin the required adaptive assessment.
      </p>
    </section>
  );
}
