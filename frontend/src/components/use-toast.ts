"use client";

import * as React from "react";

type ToastVariant = "default" | "destructive" | "success" | "info";

interface Toast {
  id: string;
  title?: string;
  description?: string;
  variant?: ToastVariant;
  action?: React.ReactNode;
  duration?: number;
}

export type { Toast, ToastVariant };

interface ToastState {
  toasts: Toast[];
}

const TOAST_LIMIT = 5;
const TOAST_REMOVE_DELAY = 10000;

function generateId() {
  return crypto.randomUUID?.() ?? Math.random().toString(36).slice(2, 11);
}

export function useToast() {
  const [state, setState] = React.useState<ToastState>({ toasts: [] });

  const toast = React.useCallback(
    (props: Omit<Toast, "id">) => {
      const id = generateId();
      const newToast: Toast = { id, duration: TOAST_REMOVE_DELAY, ...props };

      setState((prev) => {
        const next = [...prev.toasts, newToast].slice(-TOAST_LIMIT);
        return { toasts: next };
      });

      return {
        id: newToast.id,
        dismiss: () => {
          setState((prev) => ({
            toasts: prev.toasts.filter((t) => t.id !== id),
          }));
        },
        update: (updates: Partial<Toast>) => {
          setState((prev) => ({
            toasts: prev.toasts.map((t) => (t.id === id ? { ...t, ...updates } : t)),
          }));
        },
      };
    },
    []
  );

  const dismiss = React.useCallback((id?: string) => {
    setState((prev) => ({
      toasts: id ? prev.toasts.filter((t) => t.id !== id) : [],
    }));
  }, []);

  return { toast, toasts: state.toasts, dismiss };
}

export function ToastProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  return React.createElement(React.Fragment, null, children);
}
