"use client";

import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

interface AcademicTableProps {
  className?: string;
}

const HEADERS = ["Element", "Symbol", "Atomic number", "Atomic mass"];
const ROWS = [
  ["Hydrogen", "H", "1", "1.008"],
  ["Carbon", "C", "6", "12.011"],
  ["Oxygen", "O", "8", "15.999"],
  ["Sodium", "Na", "11", "22.990"],
  ["Chlorine", "Cl", "17", "35.45"],
];

export function AcademicTable({ className }: AcademicTableProps) {
  return (
    <div
      className={cn("rounded-xl border border-border bg-surface overflow-hidden", className)}
    >
      <div className="flex items-center justify-between gap-2 px-5 py-3 border-b border-border bg-surface-secondary">
        <span className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
          Table
        </span>
        <Badge tone="neutral">Sample preview</Badge>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-left text-sm">
          <thead className="bg-surface-secondary">
            <tr>
              {HEADERS.map((header, index) => (
                <th
                  key={index}
                  scope="col"
                  className="border-b border-border px-4 py-3 text-[10px] font-semibold uppercase tracking-[0.08em] text-muted"
                >
                  {header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ROWS.map((row, rowIndex) => (
              <tr
                key={rowIndex}
                className={`border-b border-border/40 ${rowIndex % 2 === 1 ? "bg-orange-light/20" : ""} last:border-b-0`}
              >
                {row.map((cell, cellIndex) => (
                  <td
                    key={cellIndex}
                    className="border-b border-border/40 px-4 py-3 text-ink last:border-b-0"
                  >
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="px-5 pt-2 pb-4 text-[11px] uppercase tracking-wider text-muted/70 text-center">
        Illustrative only · static data
      </p>
    </div>
  );
}
