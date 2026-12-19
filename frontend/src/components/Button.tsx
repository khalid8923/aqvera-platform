import * as React from "react";
import Link from "next/link";
import { cn } from "@/lib/cn";
import { LoaderIcon } from "@/components/Icons";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger" | "success" | "link";
export type ButtonSize = "sm" | "md" | "lg" | "icon";

const VARIANTS: Record<ButtonVariant, string> = {
  primary:
    "bg-orange-fill text-white border border-transparent hover:bg-orange-fill-hover hover:border-orange-fill-hover hover:shadow-sm shadow-sm",
  secondary:
    "bg-surface text-ink border border-border hover:bg-surface-secondary hover:border-border/40",
  ghost: "bg-transparent text-muted border border-transparent hover:bg-surface-secondary hover:text-ink",
  danger:
    "bg-surface text-orange border border-orange hover:bg-orange-light hover:border-orange",
  success:
    "bg-success-fill text-success-text border border-transparent hover:bg-success hover:border-success hover:shadow-sm shadow-sm",
  link: "bg-transparent text-ink border border-transparent underline underline-offset-4 hover:text-ink px-0",
};

const SIZES: Record<ButtonSize, string> = {
  sm: "h-9 px-3.5 text-sm gap-1.5",
  md: "h-11 px-5 text-sm gap-2",
  lg: "h-12 px-6 text-base gap-2",
  icon: "h-10 w-10 p-0 justify-center",
};

const BASE =
  "inline-flex items-center justify-center rounded-md font-medium transition-colors duration-150 " +
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue focus-visible:ring-offset-2 " +
  "focus-visible:ring-offset-background disabled:pointer-events-none disabled:opacity-50";

export function buttonClasses({
  variant = "primary",
  size = "md",
  className,
}: {
  variant?: ButtonVariant;
  size?: ButtonSize;
  className?: string;
} = {}) {
  return cn(BASE, VARIANTS[variant], SIZES[size], className);
}

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "primary", size = "md", loading = false, className, children, disabled, ...props },
  ref
) {
  return (
    <button
      ref={ref}
      className={buttonClasses({ variant, size, className })}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading ? <LoaderIcon size={16} className="animate-spin motion-reduce:animate-none" /> : null}
      {children}
    </button>
  );
});

export function LinkButton({
  href,
  variant = "primary",
  size = "md",
  className,
  children,
  ...props
}: {
  href: string;
  variant?: ButtonVariant;
  size?: ButtonSize;
  className?: string;
  children: React.ReactNode;
} & Omit<React.ComponentProps<typeof Link>, "href" | "className" | "children">) {
  return (
    <Link href={href} className={buttonClasses({ variant, size, className })} {...props}>
      {children}
    </Link>
  );
}