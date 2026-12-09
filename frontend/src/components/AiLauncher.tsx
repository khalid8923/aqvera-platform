"use client";

import { SparkIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { cn } from "@/lib/cn";

export function AiLauncher({ className, onOpen }: { className?: string; onOpen?: () => void }) {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) return null;

  return (
    <button
      type="button"
      onClick={onOpen}
      aria-label="Open AI study companion"
      className={cn(
        "fixed bottom-6 right-6 z-[100] flex h-12 w-12 items-center justify-center rounded-full bg-orange text-white shadow-lg shadow-orange/30 transition-transform duration-200 hover:scale-105 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-orange focus-visible:ring-offset-2 active:scale-95 motion-reduce:animate-none",
        className,
      )}
    >
      <SparkIcon size={20} />
      <span className="sr-only">AI study companion</span>
    </button>
  );
}