import { cn } from "@/lib/cn";

export function Logo({
  size = 28,
  className,
  withWordmark = true,
}: {
  size?: number;
  className?: string;
  withWordmark?: boolean;
}) {
  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 32 32"
        fill="none"
        aria-hidden="true"
        focusable="false"
      >
        <path
          d="M16 2 4 14l12 12 12-12L16 2Z"
          fill="currentColor"
          className="text-ink"
          stroke="#1E40AF"
          strokeWidth="1.5"
          strokeLinejoin="round"
        />
        <path
          d="M9 13.5 16 6.5l7 7"
          fill="none"
          stroke="#C65A2E"
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M16 2v24"
          fill="none"
          stroke="#1E40AF"
          strokeWidth="1.25"
          strokeLinecap="round"
        />
      </svg>
      {withWordmark ? (
        <span className="font-editorial text-xl font-semibold tracking-tight text-ink">
          AQVERA
        </span>
      ) : null}
    </span>
  );
}
