"use client";

import * as React from "react";
import { CloseIcon, CheckCircleIcon, AlertIcon, InfoIcon } from "@/components/Icons";
import { cn } from "@/lib/cn";
import { useToast, type Toast, ToastProvider } from "@/components/use-toast";

type ToastVariant = "default" | "destructive" | "success" | "info";

interface ToastItemProps {
  toast: Toast;
  onDismiss: (id: string) => void;
}

const VARIANT_CONFIGS: Record<ToastVariant, { bg: string; border: string; icon: React.ComponentType<{ size?: number; className?: string }>; iconBg: string; iconText: string }> = {
  default: { bg: "bg-surface", border: "border-border", icon: InfoIcon, iconBg: "bg-blue-light", iconText: "text-blue-text" },
  destructive: { bg: "bg-orange-light/60", border: "border-orange-deep/40", icon: AlertIcon, iconBg: "bg-orange-fill-hover", iconText: "text-white" },
  success: { bg: "bg-blue-light/60", border: "border-blue/40", icon: CheckCircleIcon, iconBg: "bg-blue-fill", iconText: "text-white" },
  info: { bg: "bg-surface-secondary", border: "border-border", icon: InfoIcon, iconBg: "bg-surface", iconText: "text-blue-text border border-border" },
};

function ToastItem({ toast, onDismiss }: ToastItemProps) {
  const config = VARIANT_CONFIGS[toast.variant ?? "default"];
  const Icon = config.icon;

  return (
    <div
      key={toast.id}
      className={cn(
        "pointer-events-auto relative flex items-start gap-3 rounded-lg border p-4 text-sm animate-in slide-in-from-right-2 sm:slide-in-from-bottom-4 sm:slide-in-from-top-2 duration-300",
        config.bg,
        config.border,
      )}
    >
      <div className="shrink-0">
        <span className={cn("mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded", config.iconBg)}>
          <Icon size={13} className={config.iconText} />
        </span>
      </div>
      <div className="min-w-0 flex-1">
        {toast.title ? <p className="font-semibold text-ink">{toast.title}</p> : null}
        {toast.description ? <p className="mt-0.5 leading-relaxed text-muted">{toast.description}</p> : null}
      </div>
      <div className="shrink-0 ml-auto">
        <button
          onClick={() => onDismiss(toast.id)}
          className="opacity-50 hover:opacity-100 focus-visible:opacity-100 transition-opacity p-1"
          aria-label="Dismiss"
        >
          <CloseIcon size={14} />
        </button>
      </div>
      {toast.action ? (
        <div className="mt-2 pt-2 border-t border-border/50 flex items-center gap-2">
          {toast.action}
        </div>
      ) : null}
    </div>
  );
}

export function ToastViewport({ className }: { className?: string }) {
  const { toasts, dismiss } = useToast();

  return (
    <div
      className={cn(
        "pointer-events-none fixed top-0 z-[100] flex max-h-screen w-full flex-col-reverse p-4 sm:top-4 sm:right-4 sm:flex-col sm:max-w-[420px]",
        className,
      )}
    >
      {[...toasts].reverse().map((toast) => (
        <ToastItem key={toast.id} toast={toast} onDismiss={dismiss} />
      ))}
    </div>
  );
}

export { useToast, ToastProvider };
export type { Toast, ToastVariant };
