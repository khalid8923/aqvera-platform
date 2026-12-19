import * as React from "react";
import { cn } from "@/lib/cn";
import { AlertIcon, CheckCircleIcon, InfoIcon } from "@/components/Icons";

type AlertTone = "error" | "success" | "info";

const TONES: Record<AlertTone, { wrap: string; icon: string; Icon: React.ComponentType<{ size?: number }> }> = {
  error: {
    wrap: "border-orange/40 bg-orange-light/60",
    icon: "bg-orange-fill-hover text-white",
    Icon: AlertIcon,
  },
  success: {
    wrap: "border-success/40 bg-success-light/60",
    icon: "bg-success-fill text-success-text",
    Icon: CheckCircleIcon,
  },
  info: {
    wrap: "border-border bg-surface-secondary",
    icon: "bg-surface text-ink border border-border",
    Icon: InfoIcon,
  },
};

export function Alert({
  tone = "info",
  title,
  children,
  className,
}: {
  tone?: AlertTone;
  title?: string;
  children?: React.ReactNode;
  className?: string;
}) {
  const config = TONES[tone];
  const Icon = config.Icon;
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={cn("flex items-start gap-3 rounded-lg border p-4 text-sm", config.wrap, className)}
    >
      <span className={cn("mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded", config.icon)}>
        <Icon size={14} />
      </span>
      <div className="min-w-0 text-ink">
        {title ? <p className="font-semibold">{title}</p> : null}
        {children ? <div className={cn("leading-relaxed", title && "mt-1")}>{children}</div> : null}
      </div>
    </div>
  );
}