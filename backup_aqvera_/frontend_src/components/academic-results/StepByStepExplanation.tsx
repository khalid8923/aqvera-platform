"use client";

import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface StepItem {
  title: string;
  explanation: string;
  keyConcept?: string;
}

const STEPS: StepItem[] = [
  {
    title: "Identify the reaction type",
    explanation: "Classify the chemical process as synthesis, decomposition, or replacement.",
    keyConcept: "Conservation of mass",
  },
  {
    title: "Balance the equation",
    explanation: "Adjust coefficients so atom counts match on both sides.",
    keyConcept: "Stoichiometric coefficients",
  },
  {
    title: "Calculate molar ratios",
    explanation: "Use balanced coefficients to relate reactants and products.",
    keyConcept: "Mole ratio",
  },
];

interface StepByStepExplanationProps {
  className?: string;
}

export function StepByStepExplanation({ className }: StepByStepExplanationProps) {
  return (
    <div className={cn("rounded-xl border border-border bg-surface p-5", className)}>
      <div className="flex items-center justify-between gap-2 mb-4">
        <span className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
          Academic explanation
        </span>
        <Badge tone="neutral">Sample preview</Badge>
      </div>

      <div className="space-y-4">
        {STEPS.map((step, index) => (
          <>
            <div key={index} className="flex gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-blue-fill text-white text-xs font-bold">
                {index + 1}
              </div>
              <div className="flex-1">
                <h4 className="font-medium text-ink leading-snug">{step.title}</h4>
                <p className="mt-0.5 text-sm leading-relaxed text-muted">{step.explanation}</p>
                {step.keyConcept ? (
                  <p className="mt-2 flex items-center gap-1.5 text-[10px] font-semibold text-blue-deep">
                    <span className="w-1 h-1 rounded-full bg-blue-fill" aria-hidden="true" />
                    Key concept: {step.keyConcept}
                  </p>
                ) : null}
              </div>
            </div>
            {index < STEPS.length - 1 && (
              <div className="mx-8 h-4 w-px bg-border" aria-hidden="true" />
            )}
          </>
        ))}
      </div>

      <p className="mt-6 text-[11px] uppercase tracking-wider text-muted/70 text-center">
        Illustrative only · no assessment logic
      </p>
    </div>
  );
}
