import Link from "next/link";
import { ChevronRightIcon, SectionIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import type { AcademicSection } from "@/lib/sections";
import { cn } from "@/lib/cn";

export function SectionCard({
  section,
  courseCount,
  className,
}: {
  section: AcademicSection;
  courseCount?: number;
  className?: string;
}) {
  return (
    <Link
      href={`/sections/${section.id}`}
      className={cn(
        "group flex h-full flex-col rounded-xl border border-border bg-surface p-5 transition-colors hover:border-border/40 hover:bg-surface-secondary",
        className
      )}
    >
      <div className="mb-4 flex items-start justify-between gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-surface-secondary text-ink transition-colors group-hover:bg-surface-secondary">
          <SectionIcon id={section.id} size={20} />
        </span>
        {typeof courseCount === "number" ? (
          <Badge tone={courseCount > 0 ? "neutral" : "outline"}>
            {courseCount} {courseCount === 1 ? "course" : "courses"}
          </Badge>
        ) : null}
      </div>

      <h2 className="font-editorial text-lg font-semibold leading-snug text-ink">
        {section.label}
      </h2>
      <p className="mt-2 flex-1 text-sm leading-relaxed text-muted">
        {section.description}
      </p>

      <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-ink">
        Explore section
        <ChevronRightIcon
          size={14}
          className="transition-transform group-hover:translate-x-0.5 motion-reduce:transition-none"
        />
      </span>
    </Link>
  );
}
