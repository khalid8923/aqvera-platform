import * as React from "react";
import { cn } from "@/lib/cn";

type BadgeTone = "neutral" | "warm" | "outline" | "baby-blue";

const TONES: Record<BadgeTone, string> = {
  neutral: "bg-surface text-ink border border-border",
  warm: "bg-orange-light text-orange-deep border border-orange/40",
  outline: "bg-transparent text-muted border border-border",
  "baby-blue": "bg-baby-blue text-baby-blue-text border border-baby-blue/40",
};

export function Badge({
  children,
  tone = "neutral",
  className,
  dot = false,
}: {
  children: React.ReactNode;
  tone?: BadgeTone;
  className?: string;
  dot?: boolean;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded px-2 py-0.5 text-xs font-medium",
        TONES[tone],
        className
      )}
    >
      {dot ? (
        <span
          aria-hidden="true"
          className={cn(
            "h-1.5 w-1.5 rounded-full",
            tone === "warm" ? "bg-orange-fill-hover" : tone === "baby-blue" ? "bg-baby-blue-text" : "bg-muted"
          )}
        />
      ) : null}
      {children}
    </span>
  );
}