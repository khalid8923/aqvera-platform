"use client";

import * as React from "react";
import Link from "next/link";
import { AlertIcon, RotateIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { cn } from "@/lib/cn";

interface ErrorStateProps {
  title?: string;
  description?: string | React.ReactNode;
  action?: React.ReactNode;
  retry?: () => void;
  retryLabel?: string;
  variant?: "inline" | "page";
  icon?: React.ReactNode;
}

export function ErrorState({
  title = "Something went wrong",
  description,
  action,
  retry,
  retryLabel = "Try again",
  variant = "inline",
  icon,
}: ErrorStateProps) {
  return (
    <div
      className={cn(
        "rounded-lg border border-orange-deep/40 bg-orange-light/60 p-4 text-sm",
        variant === "page" ? "text-center p-8 sm:p-12" : "flex items-start gap-3",
      )}
    >
      <div className={cn("shrink-0 mt-0.5", variant === "page" ? "mx-auto mb-4 flex h-10 w-10 items-center justify-center rounded-lg bg-orange-fill-hover text-white" : "mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded bg-orange-fill-hover text-white")}>
        {icon ?? <AlertIcon size={variant === "page" ? 24 : 14} />}
      </div>
      <div className={cn("min-w-0 flex-1", variant === "page" ? "mx-auto max-w-sm" : "min-w-0")}>
        {title ? (
          <p className={cn("font-semibold text-ink", variant === "page" ? "text-lg" : "text-sm")}>
            {title}
          </p>
        ) : null}
        {description ? (
          <p className={cn("mt-0.5 leading-relaxed text-muted", variant === "page" ? "mt-2 text-base" : "mt-0.5 text-sm")}>
            {description}
          </p>
        ) : null}
        {variant === "page" && action ? (
          <div className="mt-6 flex flex-wrap justify-center gap-3">{action}</div>
        ) : null}
        {variant === "page" && retry ? (
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Button onClick={retry}>{retryLabel}</Button>
          </div>
        ) : null}
      </div>
      {variant === "inline" && retry ? (
        <button
          type="button"
          onClick={retry}
          className="flex shrink-0 items-center gap-1 font-semibold underline underline-offset-4 hover:text-ink"
        >
          <RotateIcon size={13} />
          {retryLabel}
        </button>
      ) : null}
    </div>
  );
}

export function PageError({
  title,
  description,
  retry,
  retryLabel,
  backLink,
}: {
  title?: string;
  description?: string;
  retry?: () => void;
  retryLabel?: string;
  backLink?: { href: string; label: string };
}) {
  return (
    <div className="flex min-h-[400px] flex-col items-center justify-center text-center px-6">
      <ErrorState
        variant="page"
        title={title}
        description={description}
        retry={retry}
        retryLabel={retryLabel}
      />
      {backLink ? (
        <p className="mt-6 text-xs text-muted">
          <Link href={backLink.href} className="underline underline-offset-4 hover:text-ink hover:underline">
            {backLink.label}
          </Link>
        </p>
      ) : null}
    </div>
  );
}
