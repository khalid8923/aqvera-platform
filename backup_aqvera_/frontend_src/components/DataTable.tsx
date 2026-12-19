"use client";

import { cn } from "@/lib/cn";
import { HeatmapIcon, BarChartIcon } from "@/components/Icons";

interface DataTableProps {
  label?: string;
  rows: Array<{ label: string; value: string | number }>;
  description?: string;
  className?: string;
}

export function DataTable({
  label,
  rows,
  description,
  className,
}: DataTableProps) {
  return (
    <div
      className={cn(
        "relative rounded-xl border border-analytics-grid/40 bg-surface shadow-sm",
        className,
      )}
    >
      <div className="absolute top-4 left-4 text-[10px] font-mono text-analytics-deep/60 uppercase tracking-tighter">
        {label ?? "Data table"}
      </div>

      <div className="px-4 py-3">
        {description && (
          <p className="mb-2 text-[11px] leading-relaxed text-muted">{description}</p>
        )}
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr>
                <th className="border-b border-analytics-grid/40 px-3 py-2 text-[10px] font-medium text-analytics/60 uppercase tracking-tighter">
                  Metric
                </th>
                <th className="border-b border-analytics-grid/40 px-3 py-2 text-[10px] font-medium text-analytics/60 uppercase tracking-tighter text-right">
                  Value
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-analytics-grid/40">
              {rows.map((row, i) => (
                <tr key={i}>
                  <td className="px-3 py-2 text-[11px] text-ink font-medium">
                    {row.label}
                  </td>
                  <td className="px-3 py-2 text-[11px] font-mono text-ink text-right">
                    {row.value}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="border-t border-analytics-grid/40 px-4 py-2 flex items-center justify-between gap-2">
        <HeatmapIcon size={12} className="text-analytics/40" />
        <span className="text-[10px] text-analytics/40 uppercase tracking-tighter">
          Analytical dashboard
        </span>
        <BarChartIcon size={12} className="text-analytics/40" />
      </div>
    </div>
  );
}
