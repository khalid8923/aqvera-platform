import * as React from "react";
import { cn } from "@/lib/cn";

export const inputClasses =
  "w-full rounded-md border border-border bg-surface px-3 py-2.5 text-sm text-ink placeholder:text-muted/80 " +
  "focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/40 disabled:cursor-not-allowed disabled:bg-surface-secondary";

export function Field({
  id,
  label,
  hint,
  error,
  required,
  className,
  children,
}: {
  id: string;
  label: string;
  hint?: string;
  error?: string;
  required?: boolean;
  className?: string;
  children: (props: {
    id: string;
    "aria-describedby": string | undefined;
    "aria-invalid": boolean | undefined;
    required: boolean | undefined;
  }) => React.ReactNode;
}) {
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const describedBy = [hintId, errorId].filter(Boolean).join(" ") || undefined;

  return (
    <div className={cn("space-y-1.5", className)}>
      <label htmlFor={id} className="block text-sm font-medium text-ink">
        {label}
        {required ? <span className="ml-0.5 text-orange-deep" aria-hidden="true">*</span> : null}
        {required ? <span className="sr-only"> (required)</span> : null}
      </label>
      {children({
        id,
        "aria-describedby": describedBy,
        "aria-invalid": error ? true : undefined,
        required,
      })}
      {hint ? (
        <p id={hintId} className="text-xs leading-relaxed text-muted">
          {hint}
        </p>
      ) : null}
      {error ? (
        <p id={errorId} className="text-xs font-medium leading-relaxed text-ink">
          <span className="mr-1 inline-block rounded bg-orange-fill-hover px-1 py-0.5 text-[10px] font-semibold text-white">
            Error
          </span>
          {error}
        </p>
      ) : null}
    </div>
  );
}
