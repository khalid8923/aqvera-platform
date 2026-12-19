"use client";

import { ArrowRightIcon, SparkIcon, CalculatorIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface ToolSelectionPreviewProps {
  tool: {
    id: string;
    name: string;
    domain: string;
    description: string;
  };
  onAddToChat: () => void;
  onClose: () => void;
  className?: string;
}

export function ToolSelectionPreview({ tool, onAddToChat, onClose, className }: ToolSelectionPreviewProps) {
  return (
    <div className={cn("flex flex-col h-full", className)}>
      <div className="border-b border-border bg-surface px-5 py-4 sm:px-6 sticky top-0 z-10">
        <div className="flex items-center justify-between gap-3">
          <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close selection preview" className="h-9 w-9 shrink-0 -ml-1">
            <ArrowRightIcon size={17} className="rotate-180" />
          </Button>
          <div className="min-w-0 flex items-center gap-2">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-light text-blue-deep">
              <SparkIcon size={16} />
            </div>
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">
                Add tool to conversation
              </p>
              <h2 className="font-editorial text-base font-semibold text-ink">{tool.name}</h2>
            </div>
          </div>
          <Badge tone="neutral">Sample preview</Badge>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-5 py-6 sm:px-6 space-y-5">
        <section>
          <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl bg-blue-light text-blue-deep mb-3">
            <CalculatorIcon size={20} />
          </div>
          <h3 className="font-editorial text-lg font-semibold text-ink">{tool.name}</h3>
          <p className="mt-1 text-sm leading-relaxed text-muted">{tool.description}</p>
          <p className="mt-2 text-xs text-muted">
            Domain: {tool.domain.charAt(0).toUpperCase() + tool.domain.slice(1)}
          </p>
        </section>

        <section className="rounded-xl border border-border bg-surface p-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-muted mb-3">
            What happens next
          </p>
          <div className="space-y-3">
            <div className="flex items-start gap-3">
              <div className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-surface-secondary text-muted">
                <span className="text-[10px] font-semibold">1</span>
              </div>
              <div>
                <p className="text-sm font-medium text-ink">Select a tool from the library</p>
                <p className="mt-0.5 text-xs text-muted">
                  Choose an academic tool (e.g. Quadratic Equation Solver) to bring into your conversation.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <div className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-surface-secondary text-muted">
                <span className="text-[10px] font-semibold">2</span>
              </div>
              <div>
                <p className="text-sm font-medium text-ink">Add it to the chat</p>
                <p className="mt-0.5 text-xs text-muted">
                  The tool appears as an attachable input block in the conversation composer.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <div className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-surface-secondary text-muted">
                <span className="text-[10px] font-semibold">3</span>
              </div>
              <div>
                <p className="text-sm font-medium text-ink">Review the result</p>
                <p className="mt-0.5 text-xs text-muted">
                  Execution results render inline as academic output (formula, steps, table, or chart).
                </p>
              </div>
            </div>
          </div>
        </section>
      </div>

      <div className="border-t border-border px-5 py-4 sm:px-6">
        <Button variant="ghost" onClick={onAddToChat} className="w-full">
          Add {tool.name} to conversation
        </Button>
        <p className="mt-2 text-[11px] text-muted text-center">
          Preview only · no tool execution implemented
        </p>
      </div>
    </div>
  );
}
