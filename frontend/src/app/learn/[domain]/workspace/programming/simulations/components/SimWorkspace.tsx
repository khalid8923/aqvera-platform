"use client";

import { useState } from "react";
import Link from "next/link";
import { simulationRegistry, type SimDefinition } from "@/lib/simulation";
import { SimPlayer } from "./SimPlayer";
import { CodeIcon, BarChartIcon } from "@/components/Icons";

const CATEGORY_LABELS: Record<string, string> = {
  "data-structure": "Data structures",
  algorithm: "Algorithms",
};

const CATEGORY_ICONS: Record<string, React.ComponentType> = {
  "data-structure": BarChartIcon,
  algorithm: CodeIcon,
};

interface SimCardProps {
  definition: SimDefinition;
  selected: boolean;
  onSelect: () => void;
}

function SimCard({ definition, selected, onSelect }: SimCardProps) {
  const Icon = CATEGORY_ICONS[definition.category] ?? CodeIcon;
  const base =
    "group block p-5 rounded-xl border transition-colors duration-200 motion-reduce:transition-none";
  const className = selected
    ? `${base} border-baby-blue bg-baby-blue/10 shadow-sm`
    : `${base} border-border hover:border-baby-blue/50 hover:bg-surface-secondary`;

  return (
    <Link onClick={onSelect} className={className}>
      <div className="flex items-center gap-3 mb-2">
        <div className="w-8 h-8 rounded-lg flex items-center justify-center">
          {selected ? (
            <div className="w-5 h-5 bg-baby-blue-deep rounded-sm" />
          ) : (
            <Icon size={18} />
          )}
        </div>
        <span className="font-semibold text-ink">{definition.label}</span>
      </div>
      <p className="text-sm text-muted line-clamp-2">{definition.description}</p>
      <div className="mt-3 flex items-center gap-1 text-xs">
        <span className="px-2 py-0.5 rounded border border-border text-muted">
          {definition.category}
        </span>
        <span className="px-2 py-0.5 rounded border border-border text-muted">
          {definition.complexity.time} time
        </span>
        <span className="px-2 py-0.5 rounded border border-border text-muted">
          {definition.complexity.space} space
        </span>
      </div>
    </Link>
  );
}

export function SimWorkspace() {
  const simulations = simulationRegistry.all();
  const [selectedKey, setSelectedKey] = useState<string | null>(null);
  const selected = simulations.find((s) => s.key === selectedKey) ?? null;

  const categories = simulationRegistry.categories();

  if (!selected) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {categories.map((category) => {
            const CategoryIcon = CATEGORY_ICONS[category] ?? CodeIcon;
            const items = simulations.filter((s) => s.category === category);
            return (
              <div key={category} className="bg-card border border-border rounded-xl p-5">
                <h2 className="text-sm font-semibold text-ink uppercase tracking-wider mb-4 flex items-center gap-2">
                  <CategoryIcon size={16} />
                  {CATEGORY_LABELS[category]}
                </h2>
                <div className="space-y-2">
                  {items.map((def) => (
                    <SimCard
                      key={def.key}
                      definition={def}
                      selected={selectedKey === def.key}
                      onSelect={() => setSelectedKey(def.key)}
                    />
                  ))}
                </div>
              </div>
            );
          })}
        </div>
        <div className="bg-surface-secondary border border-border rounded-lg p-4">
          <h3 className="text-sm font-semibold text-ink mb-2">How to use</h3>
          <ul className="text-sm text-muted space-y-2 list-disc pl-5">
            <li>Select a simulation to open it.</li>
            <li>Edit the input and click &quot;Load input&quot; to initialize.</li>
            <li>
              Use Play / Pause, Step forward / backward, or Reset to control execution.
            </li>
            <li>
              Adjust the speed selector to slow down or speed up playback.
            </li>
            <li>Step backward to inspect earlier states; snapshots are preserved.</li>
          </ul>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2 mb-4">
        <Link
          href="#"
          onClick={(e) => {
            e.preventDefault();
            setSelectedKey(null);
          }}
          className="text-sm text-baby-blue-text hover:text-baby-blue-deep underline"
        >
          ← Back to simulations
        </Link>
        <span className="text-xs text-muted">·</span>
        <span className="text-sm font-semibold text-ink">{selected.label}</span>
      </div>
      <SimPlayer definition={selected} />
    </div>
  );
}
