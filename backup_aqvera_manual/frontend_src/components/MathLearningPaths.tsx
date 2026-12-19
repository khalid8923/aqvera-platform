"use client";

import { SectionIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

type MathPath = {
  id: string;
  label: string;
  description: string;
  iconId: string;
  level: "foundation" | "intermediate" | "advanced";
  toolCount: number;
};

const MATH_PATHS: MathPath[] = [
  {
    id: "foundations-arithmetic",
    label: "Foundations & Arithmetic",
    description: "Number properties, operations, fractions, decimals, and percentages.",
    iconId: "PiIcon",
    level: "foundation",
    toolCount: 6,
  },
  {
    id: "algebra-functions",
    label: "Algebra & Functions",
    description: "Equations, inequalities, functions, polynomials, and graphing.",
    iconId: "SigmaIcon",
    level: "foundation",
    toolCount: 7,
  },
  {
    id: "geometry",
    label: "Geometry",
    description: "Points, lines, angles, shapes, congruence, similarity, and proofs.",
    iconId: "CoordinatePlaneIcon",
    level: "intermediate",
    toolCount: 5,
  },
  {
    id: "trigonometry-precalculus",
    label: "Trigonometry & Precalculus",
    description: "Trigonometric functions, identities, vectors, and limits.",
    iconId: "PiIcon",
    level: "intermediate",
    toolCount: 5,
  },
  {
    id: "calculus",
    label: "Calculus",
    description: "Limits, derivatives, integrals, and applications of calculus.",
    iconId: "IntegralIcon",
    level: "advanced",
    toolCount: 6,
  },
  {
    id: "linear-algebra",
    label: "Linear Algebra",
    description: "Vectors, matrices, determinants, eigenvalues, and linear systems.",
    iconId: "CoordinatePlaneIcon",
    level: "advanced",
    toolCount: 4,
  },
  {
    id: "differential-equations",
    label: "Differential Equations",
    description: "Ordinary and partial differential equations and their solutions.",
    iconId: "IntegralIcon",
    level: "advanced",
    toolCount: 3,
  },
  {
    id: "discrete-mathematics-logic",
    label: "Discrete Mathematics & Logic",
    description: "Sets, logic, proofs, combinatorics, graph theory, and algorithms.",
    iconId: "PiIcon",
    level: "intermediate",
    toolCount: 4,
  },
  {
    id: "number-theory",
    label: "Number Theory",
    description: "Primes, divisibility, modular arithmetic, and Diophantine equations.",
    iconId: "SigmaIcon",
    level: "advanced",
    toolCount: 3,
  },
  {
    id: "numerical-methods-optimization",
    label: "Numerical Methods & Optimization",
    description: "Approximation, root-finding, integration, and optimization.",
    iconId: "IntegralIcon",
    level: "advanced",
    toolCount: 3,
  },
  {
    id: "multivariable-calculus",
    label: "Multivariable Calculus",
    description: "Partial derivatives, multiple integrals, and vector calculus.",
    iconId: "CoordinatePlaneIcon",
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
  foundation: "bg-math-fill text-white border-math",
  intermediate: "bg-baby-blue text-baby-blue-text border-baby-blue/40",
  advanced: "bg-violet-fill text-white border-violet",
};

interface MathLearningPathsProps {
  className?: string;
  onSelectPath: (id: string) => void;
  selectedPath?: string | null;
}

export function MathLearningPaths({
  className,
  onSelectPath,
  selectedPath,
}: MathLearningPathsProps) {
  return (
    <section className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between gap-3 mb-2">
        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-math-deep">
          Mathematics learning paths
        </span>
        <Badge tone="neutral">{MATH_PATHS.length} paths</Badge>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {MATH_PATHS.map((path) => {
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
                  ? "border-math bg-math-light/30"
                  : "border-border bg-surface hover:border-math/60 hover:shadow-sm",
              )}
            >
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg">
                <SectionIcon id={path.iconId} size={18} className="text-math-deep" />
              </div>
              <div className="mt-3 flex-1 min-w-0">
                <h4 className="font-medium text-ink leading-snug group-hover:text-math-deep">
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
                    isSelected ? "bg-math-fill text-white border-math" : "",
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
