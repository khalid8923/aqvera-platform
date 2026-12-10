"use client";

import { SparkIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { cn } from "@/lib/cn";

// Mint-green identity for the AI chatbot launcher only. Core AQVERA palette
// (white ~60%, baby blue ~30%, orange ~10%) is preserved; primary buttons remain
// orange. Mint is a page-specific exception documented for the AI chatbot
// launcher and its closely related UI states.
export function AiLauncher({ className, onOpen }: { className?: string; onOpen?: () => void }) {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) return null;

  return (
    <button
      type="button"
      onClick={onOpen}
      aria-label="Open AI study companion"
      title="AQVERA AI tutor — open chat"
      className={cn(
        "fixed bottom-6 right-6 z-[100] flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-mint-surface text-dark-green shadow-lg shadow-mint/40 transition-colors duration-200 hover:bg-mint-hover hover:shadow-mint/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-mint-accent focus-visible:ring-offset-2 active:scale-95 motion-reduce:transition-none",
        className,
      )}
    >
      <SparkIcon size={20} fill="none" stroke="currentColor" strokeWidth={1.75} />
      <span className="sr-only">AQVERA AI tutor</span>
    </button>
  );
}
