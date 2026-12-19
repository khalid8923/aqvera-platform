"use client";

import { useState } from "react";
import { SectionIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

type EngineeringSpecialization = {
  id: string;
  label: string;
  description: string;
  iconId: string;
  toolCount: number;
};

const SPECIALIZATIONS: EngineeringSpecialization[] = [
  {
    id: "mechanical",
    label: "Mechanical Engineering",
    description: "Statics, dynamics, thermodynamics, and machine design.",
    iconId: "GearIcon",
    toolCount: 5,
  },
  {
    id: "electrical",
    label: "Electrical Engineering",
    description: "Circuits, signals, power systems, and control theory.",
    iconId: "CircuitIcon",
    toolCount: 4,
  },
  {
    id: "civil",
    label: "Civil Engineering",
    description: "Structural analysis, materials, and infrastructure design.",
    iconId: "StructuralIcon",
    toolCount: 4,
  },
  {
    id: "chemical",
    label: "Chemical Engineering",
    description: "Reaction engineering, thermodynamics, and process design.",
    iconId: "BlueprintIcon",
    toolCount: 2,
  },
  {
    id: "industrial",
    label: "Industrial Engineering",
    description: "Operations, optimization, and systems engineering.",
    iconId: "BlueprintIcon",
    toolCount: 2,
  },
  {
    id: "materials",
    label: "Materials Engineering",
    description: "Material properties, testing, and selection.",
    iconId: "BlueprintIcon",
    toolCount: 1,
  },
  {
    id: "biomedical",
    label: "Biomedical Engineering",
    description: "Biomechanics, biomaterials, and medical device design.",
    iconId: "BlueprintIcon",
    toolCount: 1,
  },
  {
    id: "aerospace",
    label: "Aerospace Engineering",
    description: "Flight mechanics, aerodynamics, and propulsion.",
    iconId: "BlueprintIcon",
    toolCount: 1,
  },
];

interface EngineeringSpecializationsProps {
  className?: string;
  onSelectSpecialization: (id: string) => void;
  selectedSpecialization?: string | null;
}

export function EngineeringSpecializations({
  className,
  onSelectSpecialization,
  selectedSpecialization,
}: EngineeringSpecializationsProps) {
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  return (
    <section className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between gap-3 mb-2">
        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-blueprint-deep">
          Engineering specializations
        </span>
        <Badge tone="neutral">{SPECIALIZATIONS.length} fields</Badge>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {SPECIALIZATIONS.map((spec) => {
          const isSelected = selectedSpecialization === spec.id;
          const isHovered = hoveredId === spec.id;
          return (
            <button
              key={spec.id}
              type="button"
              onClick={() => void onSelectSpecialization(spec.id)}
              onMouseEnter={() => setHoveredId(spec.id)}
              onMouseLeave={() => setHoveredId(null)}
              aria-pressed={isSelected}
              className={cn(
                "group relative flex flex-col items-center justify-between rounded-xl border p-4 transition-colors cursor-pointer text-left",
                isSelected
                  ? "border-blueprint bg-blueprint-light/30"
                  : isHovered
                  ? "border-blueprint/50 hover:border-blueprint-deep"
                  : "border-border bg-surface hover:border-blueprint/60 hover:shadow-sm",
              )}
            >
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg">
                <SectionIcon id={spec.iconId} size={18} className="text-blueprint-deep" />
              </div>
              <div className="mt-3 flex-1 min-w-0">
                <h4 className="font-medium text-ink leading-snug group-hover:text-blueprint-deep">
                  {spec.label}
                </h4>
                <p className="mt-1 text-[11px] leading-relaxed text-muted line-clamp-2">
                  {spec.description}
                </p>
              </div>
              <div className="mt-3 flex items-center justify-between gap-2 w-full">
                <Badge
                  tone={isSelected ? "neutral" : "outline"}
                  className={cn(isSelected ? "bg-blueprint-fill text-white border-blueprint" : "")}
                >
                  {spec.toolCount}
                </Badge>
                <div className="w-px h-5 bg-border/40" aria-hidden="true" />
                <span className="text-[10px] uppercase tracking-tighter text-muted">
                  {spec.id.charAt(0).toUpperCase() + spec.id.slice(1)}
                </span>
              </div>
            </button>
          );
        })}
      </div>

      <p className="text-[11px] uppercase tracking-wider text-muted/70 text-center mt-3">
        Select a specialization to view its foundation assessment requirements.
      </p>
    </section>
  );
}
