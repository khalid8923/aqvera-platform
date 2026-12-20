"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import {
  BookIcon,
  ClockIcon,
  ChevronRightIcon,
  GraduationIcon,
} from "@/components/Icons";
import { Badge } from "@/components/Badge";

export interface DiscoveryCourse {
  id: number;
  title: string;
  course_code?: string | null;
  subject_domain?: string | null;
  description?: string | null;
  difficulty_level?: string | null;
  estimated_hours?: number | null;
  is_published?: boolean;
  is_archived?: boolean;
  lessonCount?: number;
  moduleCount?: number;
  progress?: number | null;
  pathLabel?: string | null;
}

interface DiscoveryCourseCardProps {
  course: DiscoveryCourse;
  className?: string;
}

const DIFFICULTY_LABELS: Record<string, string> = {
  beginner: "Beginner",
  intermediate: "Intermediate",
  advanced: "Advanced",
};

const DIFFICULTY_TONES: Record<string, string> = {
  beginner: "bg-success-light text-success border border-success/40",
  intermediate: "bg-baby-blue text-baby-blue-text border border-baby-blue/40",
  advanced: "bg-orange-light text-orange-deep border border-orange/40",
};

export function DiscoveryCourseCard({
  course,
  className,
}: DiscoveryCourseCardProps) {
  const levelLabel =
    course.difficulty_level &&
    DIFFICULTY_LABELS[course.difficulty_level]
      ? DIFFICULTY_LABELS[course.difficulty_level]
      : "Not set";
  const levelTone =
    course.difficulty_level && DIFFICULTY_TONES[course.difficulty_level]
      ? DIFFICULTY_TONES[course.difficulty_level]
      : "bg-surface text-muted border border-border";

  const isAvailable =
    course.is_published !== false && course.is_archived !== true;

  return (
    <Link
      href={`/courses/${course.id}`}
      className="block min-w-0"
    >
      <article
        className={cn(
          "group relative flex flex-col rounded-xl border border-border bg-surface p-5 hover:border-blue/50 hover:shadow-sm transition-colors cursor-pointer",
          !isAvailable && "opacity-75",
          className,
        )}
      >
        {!isAvailable && (
          <div className="absolute top-4 right-4 flex h-6 w-6 items-center justify-center rounded-full bg-orange-fill text-white text-[10px] font-semibold" aria-label="Unavailable">
            ?
          </div>
        )}
        <div className="flex-1 min-w-0">
          <h3 className="font-editorial text-lg font-semibold text-ink leading-snug group-hover:text-blue-deep">
            {course.title}
          </h3>
          {course.course_code && (
            <p className="mt-1 text-xs text-muted">{course.course_code}</p>
          )}
          {course.subject_domain && (
            <p className="mt-1 text-xs font-medium text-blue-deep">
              {course.subject_domain.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}
            </p>
          )}
          {course.pathLabel && (
            <p className="mt-1 text-xs text-muted">
              Path: {course.pathLabel}
            </p>
          )}
          {course.description && (
            <p className="mt-2 text-sm leading-relaxed text-muted line-clamp-2">
              {course.description}
            </p>
          )}
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
          <div className="flex items-center gap-1">
            <BookIcon size={12} />
            <span>
              {course.moduleCount ?? 0} module{course.moduleCount === 1 ? "" : "s"}
            </span>
          </div>
          <div className="flex items-center gap-1">
            <ClockIcon size={12} />
            <span>
              {course.estimated_hours != null
                ? `${course.estimated_hours} hrs`
                : "Not set"}
            </span>
          </div>
          <Badge
            tone="neutral"
            className={cn("px-2 py-1", levelTone)}
          >
            {levelLabel}
          </Badge>
          {!isAvailable && (
            <Badge tone="warm" className="px-2 py-1">
              Unavailable
            </Badge>
          )}
        </div>

        {course.progress != null && course.progress > 0 && (
          <div className="mt-3 h-1.5 w-full rounded-full bg-surface-secondary overflow-hidden">
            <div
              className="h-full bg-blue-fill transition-all duration-500"
              style={{ width: `${Math.min(course.progress, 100)}%` }}
            />
          </div>
        )}

        <div className="mt-4 flex items-center justify-between">
          <span className="text-[10px] uppercase tracking-tighter text-muted">
            {isAvailable ? "Open course" : "Coming soon"}
          </span>
          <ChevronRightIcon size={14} className="shrink-0 text-muted group-hover:text-blue-deep" />
        </div>
      </article>
    </Link>
  );
}

interface DomainDiscoveryCardProps {
  domain: {
    key: string;
    label: string;
    description: string | null;
    is_complete: boolean;
    total_concepts: number;
    verified_sources: number;
    courseCount?: number;
  };
  className?: string;
}

export function DomainDiscoveryCard({
  domain,
  className,
}: DomainDiscoveryCardProps) {
  const statusConfig = domain.is_complete
    ? { label: "Ready", tone: "bg-success-light text-success border border-success/40" as string }
    : domain.verified_sources > 0
      ? { label: "Partial", tone: "bg-baby-blue text-baby-blue-text border border-baby-blue/40" as string }
      : { label: "Coming soon", tone: "bg-surface text-muted border border-border" as string };

  return (
    <article
      className={cn(
        "group relative flex flex-col rounded-xl border border-border bg-surface p-5 hover:border-blue/50 hover:shadow-sm transition-colors",
        className,
      )}
    >
      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-light text-blue-deep mb-4">
        <GraduationIcon size={18} />
      </div>
      <Link
        href={`/learn/${domain.key}`}
        className="inline-block min-w-0"
      >
        <h3 className="font-editorial text-lg font-semibold text-ink leading-snug group-hover:text-blue-deep">
          {domain.label}
        </h3>
      </Link>
      {domain.description && (
        <p className="mt-1 text-sm leading-relaxed text-muted line-clamp-2">
          {domain.description}
        </p>
      )}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
        <div className="flex items-center gap-1">
          <BookIcon size={12} />
          <span>{domain.courseCount ?? 0} course(s)</span>
        </div>
        <Badge tone="neutral" className={cn("px-2 py-1", statusConfig.tone)}>
          {statusConfig.label}
        </Badge>
      </div>
      <div className="mt-auto pt-4 border-t border-border">
        <p className="text-[10px] uppercase tracking-tighter text-muted">
          Open domain
        </p>
        <ChevronRightIcon size={14} className="shrink-0 text-muted group-hover:text-blue-deep" />
      </div>
    </article>
  );
}
