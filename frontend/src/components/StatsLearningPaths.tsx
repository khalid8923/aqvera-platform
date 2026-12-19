"use client";

import { SectionIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

type StatsPath = {
  id: string;
  label: string;
  description: string;
  iconId: string;
  level: "foundation" | "intermediate" | "advanced";
  toolCount: number;
};

const STATS_PATHS: StatsPath[] = [
  {
    id: "data-foundations-preparation",
    label: "Data Foundations & Preparation",
    description: "Data cleaning, validation, transformation, and preparation for analysis.",
    iconId: "DataTableIcon",
    level: "foundation",
    toolCount: 6,
  },
  {
    id: "descriptive-statistics-eda",
    label: "Descriptive Statistics & EDA",
    description: "Measures of center, spread, distribution, and exploratory data analysis.",
    iconId: "BarChartIcon",
    level: "foundation",
    toolCount: 7,
  },
  {
    id: "statistical-visualization",
    label: "Statistical Visualization",
    description: "Charts, plots, histograms, box plots, and visual data storytelling.",
    iconId: "ScatterIcon",
    level: "intermediate",
    toolCount: 6,
  },
  {
    id: "probability-combinatorics",
    label: "Probability & Combinatorics",
    description: "Counting rules, probability axioms, conditional probability, and Bayes' theorem.",
    iconId: "HeatmapIcon",
    level: "intermediate",
    toolCount: 5,
  },
  {
    id: "random-variables-distributions",
    label: "Random Variables & Distributions",
    description: "Discrete and continuous distributions, expected value, and variance.",
    iconId: "ScatterIcon",
    level: "advanced",
    toolCount: 6,
  },
  {
    id: "sampling-statistical-simulation",
    label: "Sampling & Statistical Simulation",
    description: "Sampling methods, bootstrapping, Monte Carlo simulation, and random sampling.",
    iconId: "BarChartIcon",
    level: "advanced",
    toolCount: 5,
  },
  {
    id: "statistical-inference-hypothesis-testing",
    label: "Statistical Inference & Hypothesis Testing",
    description: "Confidence intervals, p-values, t-tests, chi-square, and ANOVA.",
    iconId: "HeatmapIcon",
    level: "advanced",
    toolCount: 7,
  },
  {
    id: "regression-statistical-modeling",
    label: "Regression & Statistical Modeling",
    description: "Linear and logistic regression, model fit, and prediction.",
    iconId: "CoordinatePlaneIcon",
    level: "advanced",
    toolCount: 6,
  },
];

const LEVEL_TONE: Record<string, "neutral" | "warm" | "outline" | "baby-blue"> = {
  foundation: "neutral",
  intermediate: "baby-blue",
  advanced: "neutral",
};

const LEVEL_CLASS: Record<string, string> = {
  foundation: "bg-analytics-fill text-white border-analytics",
  intermediate: "bg-baby-blue text-baby-blue-text border-baby-blue/40",
  advanced: "bg-violet-fill text-white border-violet",
};

interface StatsLearningPathsProps {
  className?: string;
  onSelectPath: (id: string) => void;
  selectedPath?: string | null;
}

export function StatsLearningPaths({
  className,
  onSelectPath,
  selectedPath,
}: StatsLearningPathsProps) {
  return (
    <section className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between gap-3 mb-2">
        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-analytics-deep">
          Statistics learning paths
        </span>
        <Badge tone="neutral">{STATS_PATHS.length} paths</Badge>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {STATS_PATHS.map((path) => {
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
                  ? "border-analytics bg-analytics-light/30"
                  : "border-border bg-surface hover:border-analytics/60 hover:shadow-sm",
              )}
            >
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg">
                <SectionIcon id={path.iconId} size={18} className="text-analytics-deep" />
              </div>
              <div className="mt-3 flex-1 min-w-0">
                <h4 className="font-medium text-ink leading-snug group-hover:text-analytics-deep">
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
                    isSelected ? "bg-analytics-fill text-white border-analytics" : "",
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
