"use client";

import { ChevronLeftIcon, CalculatorIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Field } from "@/components/Field";
import { cn } from "@/lib/cn";

interface ToolDetailsViewProps {
  tool: {
    id: string;
    name: string;
    domain: string;
    category: string;
    description: string;
    difficulty: string;
    available: boolean;
    purpose: string;
    inputs: Array<{ name: string; type: string; description: string; required?: boolean }>;
    outputs: Array<{ name: string; description: string }>;
  };
  onBack: () => void;
  onRun?: () => void;
  className?: string;
}

export function ToolDetailsView({ tool, onBack, onRun, className }: ToolDetailsViewProps) {
  return (
    <div className={cn("flex flex-col h-full", className)}>
      <div className="border-b border-border bg-surface px-5 py-4 sm:px-6 sticky top-0 z-10">
        <div className="flex items-center justify-between gap-3">
          <Button variant="ghost" size="icon" onClick={onBack} aria-label="Back to tools library" className="h-9 w-9 shrink-0 -ml-1">
            <ChevronLeftIcon size={17} />
          </Button>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-light text-blue-deep">
                <CalculatorIcon size={16} />
              </div>
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">
                  {tool.domain.charAt(0).toUpperCase() + tool.domain.slice(1)}
                </p>
                <h1 className="font-editorial text-base font-semibold text-ink">{tool.name}</h1>
              </div>
            </div>
            <p className="mt-1 text-xs text-muted">{tool.category} · {tool.difficulty}</p>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone={tool.available ? "neutral" : "warm"}>
              {tool.available ? "Available (preview)" : "Unavailable"}
            </Badge>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-5 py-6 sm:px-6 space-y-6">
        <section>
          <p className="text-sm leading-relaxed text-ink">{tool.description}</p>
          <p className="mt-3 text-sm leading-relaxed text-muted">{tool.purpose}</p>
          <div className="mt-3 rounded-lg border border-border bg-surface-secondary p-3">
            <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">Usage</p>
            <p className="mt-1 text-xs text-muted">
              Select values for each expected input, then review the illustrative output below.
            </p>
          </div>
        </section>

        <section>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Expected inputs</h2>
            <span className="text-xs text-muted">{tool.inputs.length} fields</span>
          </div>
          <div className="space-y-3">
            {tool.inputs.map((input) => (
              <Field
                key={input.name}
                id={`detail-input-${input.name}`}
                label={input.name}
                hint={input.description}
                required={input.required}
              >
                {({ id, "aria-describedby": describedBy, "aria-invalid": ariaInvalid, required }) => (
                  <input
                    id={id}
                    aria-describedby={describedBy}
                    aria-invalid={ariaInvalid}
                    required={required}
                    type="text"
                    placeholder={`e.g. ${input.name.toLowerCase()}`}
                    className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/60 focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/40 disabled:cursor-not-allowed"
                    disabled
                  />
                )}
              </Field>
            ))}
          </div>
        </section>

        <section>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Expected outputs</h2>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {tool.outputs.map((output) => (
              <div
                key={output.name}
                className="rounded-lg border border-border bg-surface p-3"
              >
                <p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted">
                  {output.name}
                </p>
                <p className="mt-1 text-sm text-ink">{output.description}</p>
              </div>
            ))}
            {tool.outputs.length === 0 && (
              <div className="col-span-2 rounded-lg border border-border bg-surface-secondary p-4 text-center">
                <p className="text-sm text-muted">No output fields defined for this sample tool.</p>
              </div>
            )}
          </div>
        </section>

        <section className="rounded-xl border border-border bg-surface p-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted mb-3">
            Example preview
          </p>
          <div className="rounded-lg border border-border bg-surface-secondary p-3 text-xs leading-relaxed text-muted">
            Illustrative output only. This sample tool does not execute any calculation.
          </div>
        </section>

        <div className="mt-auto border-t border-border pt-5 flex items-center justify-between gap-3">
          <p className="text-[11px] text-muted">
            Sample preview · illustrative only · no tool execution
          </p>
          <Button
            variant={tool.available ? "secondary" : "ghost"}
            onClick={onRun}
            disabled={!tool.available}
            aria-label="Run tool (future execution)"
          >
            Run tool (future)
          </Button>
        </div>
      </div>
    </div>
  );
}
