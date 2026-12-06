"use client";

import * as React from "react";
import { SparkIcon, MessageIcon, CloseIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { useAuth } from "@/components/AuthContext";
import Link from "next/link";
import { cn } from "@/lib/cn";

export function AiLauncher({ className }: { className?: string }) {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) return null;

  return (
    <button
      type="button"
      aria-label="Open AI study companion"
      className={cn(
        "fixed bottom-6 right-6 z-[100] flex h-12 w-12 items-center justify-center rounded-full bg-blue text-white shadow-lg transition-transform duration-200 hover:scale-105 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue focus-visible:ring-offset-2 active:scale-95 motion-reduce:animate-none",
        className,
      )}
    >
      <SparkIcon size={20} />
      <span className="sr-only">AI study companion</span>
    </button>
  );
}
