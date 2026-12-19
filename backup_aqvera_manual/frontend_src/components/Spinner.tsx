import { cn } from "@/lib/cn";

export function Spinner({
  className,
  size = "sm",
}: {
  className?: string;
  size?: "sm" | "md" | "lg";
}) {
  const sizes = {
    sm: "h-5 w-5",
    md: "h-8 w-8",
    lg: "h-12 w-12",
  };

  return (
    <div
      role="status"
      aria-label="Loading"
      className={cn(
        "relative flex size-full shrink-0 overflow-hidden rounded-full border-2 border-blue/20 bg-transparent animate-spin motion-reduce:animate-none",
        sizes[size],
        className,
      )}
    >
      <div className="absolute inset-0 -translate-x-1/2 -translate-y-1/2 border-t-2 border-blue animate-[spin_1s_linear_infinite] motion-reduce:animate-none" />
    </div>
  );
}

export function PageLoading({ className }: { className?: string }) {
  return (
    <div className={cn("flex h-full flex-col items-center justify-center gap-3", className)}>
      <Spinner size="md" />
      <p className="text-sm text-muted">Loading…</p>
    </div>
  );
}

export function SectionLoading({ count = 3 }: { count?: number }) {
  return (
    <div className="space-y-4" aria-hidden="true">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="rounded-lg border border-border bg-surface p-4">
          <div className="space-y-3">
            <div className="h-4 w-1/2 animate-pulse rounded-md bg-surface-secondary motion-reduce:animate-none" />
            <div className="h-3 w-3/4 animate-pulse rounded-md bg-surface-secondary motion-reduce:animate-none" />
          </div>
        </div>
      ))}
    </div>
  );
}
