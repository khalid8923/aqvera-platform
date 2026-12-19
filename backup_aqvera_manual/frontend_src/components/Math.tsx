"use client";

import { cn } from "@/lib/cn";

interface MathProps {
  expression: string;
  inline?: boolean;
  className?: string;
}

/**
 * Renders a mathematical expression without external dependencies.
 *
 * Expressions are shown in a monospace, serif-inspired treatment suitable for
 * academic notation (e.g. E = mc^2, F = ma, ∫, ∑). Superscripts (`^2`) and
 * subscripts (`_1`) are rendered using CSS vertical alignment so the notation
 * remains legible across all academic domains.
 */
export function Math({
  expression,
  inline = true,
  className,
}: MathProps) {
  const parts = expression.split(/(\^\{[^}]+\}|\^.\}|\_{[^}]+\}|_\.)/g).map(
    (part) => {
      const superMatch = part.match(/^\^(.+)$/);
      const subMatch = part.match(/^_(.+)$/);
      if (superMatch) {
        return (
          <span
            key={part}
            className="text-[0.75em] font-mono"
            style={{ verticalAlign: "0.5em", marginLeft: "-0.1em" }}
          >
            {superMatch[1]}
          </span>
        );
      }
      if (subMatch) {
        return (
          <span
            key={part}
            className="text-[0.75em] font-mono"
            style={{ verticalAlign: "-0.25em", marginLeft: "-0.1em" }}
          >
            {subMatch[1]}
          </span>
        );
      }
      return <span key={part} className="font-mono">{part}</span>;
    },
  );

  return (
    <span
      className={cn(
        "font-mono text-sm text-ink select-text",
        inline ? "" : "block my-2",
        className,
      )}
    >
      {parts}
    </span>
  );
}
