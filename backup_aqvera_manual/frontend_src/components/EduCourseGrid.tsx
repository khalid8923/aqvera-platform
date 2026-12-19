"use client";

import { cn } from "@/lib/cn";

interface EduCourseGridProps {
  children: React.ReactNode;
  cols?: "sm" | "lg" | "xl";
  className?: string;
}

const COLS: Record<string, string> = {
  sm: "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3",
  lg: "grid-cols-1 lg:grid-cols-2 xl:grid-cols-3",
  xl: "grid-cols-1 xl:grid-cols-3 2xl:grid-cols-4",
};

export function EduCourseGrid({ children, cols = "lg", className }: EduCourseGridProps) {
  return (
    <div className={cn("grid gap-4", COLS[cols], className)}>{children}</div>
  );
}
