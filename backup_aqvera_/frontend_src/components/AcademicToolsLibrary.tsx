"use client";

import { useState } from "react";
import { LibraryHeader } from "@/components/LibraryHeader";
import { ToolSearch } from "@/components/ToolSearch";
import { CategoryFilter } from "@/components/CategoryFilter";
import { ToolDomainCard } from "@/components/ToolDomainCard";
import { ToolList } from "@/components/ToolList";
import { cn } from "@/lib/cn";

const DOMAIN_INVENTORY: Array<{
  id: string;
  label: string;
  count: number;
  description: string;
}> = [
  {
    id: "biology",
    label: "Biology",
    count: 40,
    description: "Cellular biology, genetics, and life sciences tooling.",
  },
  {
    id: "chemistry",
    label: "Chemistry",
    count: 40,
    description: "Stoichiometry, molecular structure, and reaction analysis.",
  },
  {
    id: "earth_sciences",
    label: "Earth Sciences",
    count: 20,
    description: "Geology, meteorology, and environmental systems.",
  },
  {
    id: "economics",
    label: "Economics",
    count: 20,
    description: "Macroeconomics, microeconomics, and financial models.",
  },
  {
    id: "engineering",
    label: "Engineering",
    count: 20,
    description: "Mechanical, civil, and applied technology calculations.",
  },
  {
    id: "linguistics",
    label: "Linguistics",
    count: 20,
    description: "Language structure, phonetics, and computational linguistics.",
  },
  {
    id: "mathematics",
    label: "Mathematics",
    count: 40,
    description: "Algebra, calculus, and symbolic problem solving.",
  },
  {
    id: "physics",
    label: "Physics",
    count: 40,
    description: "Mechanics, electromagnetism, thermodynamics, and optics.",
  },
  {
    id: "programming",
    label: "Programming",
    count: 40,
    description: "Code execution, algorithms, and software tooling.",
  },
  {
    id: "statistics",
    label: "Statistics",
    count: 40,
    description: "Probability, inference, and data analysis tools.",
  },
];

const TOTAL_TOOLS = DOMAIN_INVENTORY.reduce((sum, item) => sum + item.count, 0);

// Sample tools shown in the listing. Clearly illustrative — not real AQVERA tool definitions.
const SAMPLE_TOOLS = [
  {
    id: "math-quadratic-solver",
    name: "Quadratic Equation Solver",
    domain: "mathematics",
    category: "Algebra",
    description: "Solves ax² + bx + c = 0 and shows the discriminant and roots.",
    difficulty: "core",
    available: true,
  },
  {
    id: "chem-molar-mass",
    name: "Molar Mass Calculator",
    domain: "chemistry",
    category: "Stoichiometry",
    description: "Computes molar mass from a chemical formula.",
    difficulty: "core",
    available: true,
  },
  {
    id: "phys-newton-second",
    name: "Newton's Second Law",
    domain: "physics",
    category: "Mechanics",
    description: "Computes F = ma given mass and acceleration.",
    difficulty: "core",
    available: true,
  },
  {
    id: "prog-gcd-lcm",
    name: "GCD & LCM Calculator",
    domain: "programming",
    category: "Number Theory",
    description: "Computes greatest common divisor and least common multiple.",
    difficulty: "core",
    available: true,
  },
  {
    id: "stat-normal-dist",
    name: "Normal Distribution",
    domain: "statistics",
    category: "Probability",
    description: "Evaluates the normal PDF/CDF for a given mean and std dev.",
    difficulty: "advanced",
    available: true,
  },
  {
    id: "bio-dna-transcribe",
    name: "DNA Transcription",
    domain: "biology",
    category: "Genetics",
    description: "Transcribes a DNA sequence into mRNA.",
    difficulty: "core",
    available: false,
  },
];

interface AcademicToolsLibraryProps {
  className?: string;
  onSelectTool?: (tool: { id: string }) => void;
  onBack?: () => void;
}

export function AcademicToolsLibrary({
  className,
  onSelectTool,
  onBack,
}: AcademicToolsLibraryProps) {
  const [selectedDomain, setSelectedDomain] = useState<string | null>(null);

  const filteredTools = SAMPLE_TOOLS.filter(
    (tool) => selectedDomain === null || tool.domain === selectedDomain,
  );

  return (
    <div className={cn("flex flex-col h-full", className)}>
      <LibraryHeader
        title="Explore academic tools"
        description="Browse deterministic calculators across ten academic domains. Inventory shown is sample metadata; tools are illustrative previews."
        toolCount={TOTAL_TOOLS}
        onBack={onBack}
      />

      <div className="flex-1 overflow-y-auto px-5 py-6 sm:px-6">
        <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4 mb-6">
          <div className="flex-1 min-w-0">
            <ToolSearch />
          </div>
          <CategoryFilter
            domains={DOMAIN_INVENTORY}
            selectedDomain={selectedDomain}
            onSelectDomain={setSelectedDomain}
          />
        </div>

        <section className="mb-8">
          <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted mb-3">
            Browse by domain
          </p>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
            {DOMAIN_INVENTORY.map((domain) => (
              <ToolDomainCard
                key={domain.id}
                {...domain}
                selected={selectedDomain === domain.id}
                onSelect={() => setSelectedDomain(domain.id)}
              />
            ))}
          </div>
        </section>

        <section>
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-editorial text-lg font-semibold text-ink">Tool listing</h2>
            <span className="text-xs text-muted">{filteredTools.length} sample tools</span>
          </div>
          <ToolList
            tools={filteredTools}
            onSelectTool={onSelectTool ?? (() => {})}
          />
        </section>

        <p className="mt-8 text-[11px] uppercase tracking-wider text-muted/70 text-center">
          Sample preview · illustrative only · no tools integrated
        </p>
      </div>
    </div>
  );
}
