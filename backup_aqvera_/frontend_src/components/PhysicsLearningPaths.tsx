"use client";

import { SectionIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

type PhysicsPath = {
  id: string;
  label: string;
  description: string;
  iconId: string;
  level: "foundation" | "intermediate" | "advanced";
  toolCount: number;
};

const PHYSICS_PATHS: PhysicsPath[] = [
  {
    id: "measurement-units-vectors",
    label: "Measurement, Units & Vectors",
    description: "Units, dimensional analysis, significant figures, and vector operations.",
    iconId: "GridIcon",
    level: "foundation",
    toolCount: 6,
  },
  {
    id: "classical-mechanics-kinematics",
    label: "Classical Mechanics & Kinematics",
    description: "Motion in one and two dimensions, displacement, velocity, and acceleration.",
    iconId: "VectorIcon",
    level: "foundation",
    toolCount: 7,
  },
  {
    id: "dynamics-energy-momentum",
    label: "Dynamics, Energy & Momentum",
    description: "Newton's laws, forces, work, energy, power, and conservation laws.",
    iconId: "ForceIcon",
    level: "intermediate",
    toolCount: 7,
  },
  {
    id: "rotation-gravitation-orbits",
    label: "Rotation, Gravitation & Orbits",
    description: "Rotational motion, torque, angular momentum, and gravitational orbits.",
    iconId: "VectorIcon",
    level: "intermediate",
    toolCount: 6,
  },
  {
    id: "oscillations-waves-sound",
    label: "Oscillations, Waves & Sound",
    description: "Simple harmonic motion, wave properties, sound, and resonance.",
    iconId: "WaveIcon",
    level: "intermediate",
    toolCount: 6,
  },
  {
    id: "electricity-magnetism",
    label: "Electricity & Magnetism",
    description: "Electric charge, fields, circuits, magnetism, and electromagnetic induction.",
    iconId: "CircuitIcon",
    level: "advanced",
    toolCount: 6,
  },
  {
    id: "optics-light",
    label: "Optics & Light",
    description: "Reflection, refraction, lenses, mirrors, and wave optics.",
    iconId: "WaveIcon",
    level: "advanced",
    toolCount: 5,
  },
  {
    id: "thermal-physics-fluid-mechanics",
    label: "Thermal Physics & Fluid Mechanics",
    description: "Temperature, heat transfer, thermodynamics, and fluid behavior.",
    iconId: "WaveIcon",
    level: "advanced",
    toolCount: 6,
  },
  {
    id: "modern-physics-quantum-mechanics",
    label: "Modern Physics & Quantum Mechanics",
    description: "Relativity, quantum concepts, atomic models, and nuclear physics.",
    iconId: "AtomIcon",
    level: "advanced",
    toolCount: 5,
  },
];

const LEVEL_TONE: Record<string, "neutral" | "warm" | "outline" | "baby-blue"> = {
  foundation: "neutral",
  intermediate: "baby-blue",
  advanced: "neutral",
};

const LEVEL_CLASS: Record<string, string> = {
  foundation: "bg-physics-fill text-white border-physics",
  intermediate: "bg-baby-blue text-baby-blue-text border-baby-blue/40",
  advanced: "bg-violet-fill text-white border-violet",
};

interface PhysicsLearningPathsProps {
  className?: string;
  onSelectPath: (id: string) => void;
  selectedPath?: string | null;
}

export function PhysicsLearningPaths({
  className,
  onSelectPath,
  selectedPath,
}: PhysicsLearningPathsProps) {
  return (
    <section className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between gap-3 mb-2">
        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-physics-deep">
          Physics learning paths
        </span>
        <Badge tone="neutral">{PHYSICS_PATHS.length} paths</Badge>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {PHYSICS_PATHS.map((path) => {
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
                  ? "border-physics bg-physics-light/30"
                  : "border-border bg-surface hover:border-physics/60 hover:shadow-sm",
              )}
            >
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg">
                <SectionIcon id={path.iconId} size={18} className="text-physics-deep" />
              </div>
              <div className="mt-3 flex-1 min-w-0">
                <h4 className="font-medium text-ink leading-snug group-hover:text-physics-deep">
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
                    isSelected ? "bg-physics-fill text-white border-physics" : "",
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
