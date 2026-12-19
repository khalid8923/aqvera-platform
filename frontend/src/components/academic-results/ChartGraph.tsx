"use client";

import { ChartIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface ChartGraphProps {
  className?: string;
}

export function ChartGraph({ className }: ChartGraphProps) {
  const series = [
    { label: "Week 1", value: 62 },
    { label: "Week 2", value: 78 },
    { label: "Week 3", value: 55 },
    { label: "Week 4", value: 90 },
    { label: "Week 5", value: 70 },
    { label: "Week 6", value: 85 },
  ];
  const max = Math.max(...series.map((s) => s.value));

  return (
    <div
      className={cn("rounded-xl border border-border bg-surface p-5", className)}
    >
      <div className="flex items-center justify-between gap-2 mb-4">
        <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
          <ChartIcon size={13} className="text-blue-deep" />
          Chart / graph
        </div>
        <Badge tone="neutral">Sample preview</Badge>
      </div>

      <div>
        <h3 className="font-editorial text-base font-semibold text-ink">Sample performance trend</h3>
        <p className="mt-1 text-xs text-muted">Illustrative scores across six weeks · not generated from data</p>
      </div>

      <div className="mt-4 flex items-end gap-2 h-32">
        {series.map((point, index) => {
          const height = Math.round((point.value / max) * 100);
          return (
            <div
              key={index}
              className="flex flex-col items-center gap-1.5 w-full min-w-[40px]"
            >
              <div
                className="w-full bg-blue-light rounded-t-md transition-all duration-300 ease-out"
                style={{ height: `${height}%` }}
              >
                <span className="absolute -top-8 left-1/2 -translate-x-1/2 text-[10px] font-semibold text-ink opacity-0 group-hover:opacity-100">
                  {point.value}
                </span>
              </div>
              <span className="text-[10px] text-muted leading-none">{point.label}</span>
            </div>
          );
        })}
      </div>

      <div className="mt-3 flex items-center justify-between text-[10px] uppercase tracking-[0.08em] text-muted">
        <span>Low</span>
        <span>High</span>
      </div>

      <p className="mt-4 text-[11px] uppercase tracking-wider text-muted/70 text-center">
        Illustrative only · no chart engine
      </p>
    </div>
  );
}
