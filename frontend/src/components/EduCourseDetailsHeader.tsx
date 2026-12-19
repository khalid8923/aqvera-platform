"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import { ArrowLeftIcon, BookIcon, ClockIcon, ChevronRightIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";
import type { Course } from "@/lib/types";

interface EduCourseDetailsHeaderProps {
  course: Course;
  sectionLabel?: string | null;
  enrolled: boolean;
  onEnroll: () => void;
  enrolling: boolean;
  onContinue?: () => void;
  isOwner?: boolean;
  onPublish?: () => void;
  publishing: number | null;
  onEdit?: () => void;
  className?: string;
}

export function EduCourseDetailsHeader({
  course,
  sectionLabel,
  enrolled,
  onEnroll,
  enrolling,
  onContinue,
  isOwner = false,
  onPublish,
  publishing,
  onEdit,
  className,
}: EduCourseDetailsHeaderProps) {
  const levelLabel =
    course.difficulty_level === "beginner"
      ? "Beginner"
      : course.difficulty_level === "intermediate"
        ? "Intermediate"
        : course.difficulty_level === "advanced"
          ? "Advanced"
          : "Not set";

  return (
    <section className={cn("rounded-xl border border-border bg-surface p-6", className)}>
      <div className="mb-4 flex items-center justify-between gap-3 flex-wrap">
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted">
            About this course
          </p>
          <h2 className="font-editorial text-2xl font-semibold text-ink leading-tight">
            {course.title}
          </h2>
          {course.description && (
            <p className="mt-2 text-sm leading-relaxed text-muted">
              {course.description}
            </p>
          )}
        </div>
        <div className="flex items-center gap-2">
          {!enrolled ? (
            <Button onClick={onEnroll} loading={enrolling} disabled={enrolling} className="whitespace-nowrap">
              <BookIcon size={16} className="mr-2" />
              Start learning
            </Button>
          ) : onContinue ? (
            <Button onClick={onContinue} className="whitespace-nowrap">
              <BookIcon size={16} className="mr-2" />
              Continue learning
            </Button>
          ) : null}
          {isOwner && onEdit ? (
            <Button variant="secondary" size="sm" onClick={onEdit} className="whitespace-nowrap">
              Edit course
            </Button>
          ) : null}
        </div>
      </div>

      <dl className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div>
          <dt className="text-xs text-muted">Section</dt>
          <dd className="mt-1 text-sm font-medium text-ink">
            {sectionLabel ?? course.subject_domain ?? "General"}
          </dd>
        </div>
        <div>
          <dt className="text-xs text-muted">Content language</dt>
          <dd className="mt-1 text-sm font-medium text-ink">
            {course.primary_language === "ar" ? "Arabic" : "English"}
          </dd>
        </div>
        <div>
          <dt className="text-xs text-muted">Difficulty</dt>
          <dd className="mt-1 text-sm font-medium text-ink">{levelLabel}</dd>
        </div>
        <div>
          <dt className="text-xs text-muted">Estimated time</dt>
          <dd className="mt-1 text-sm font-medium text-ink">
            {course.estimated_hours != null ? `${course.estimated_hours} hours` : "Not set"}
          </dd>
        </div>
        <div>
          <dt className="text-xs text-muted">Status</dt>
          <dd className="mt-1 flex items-center gap-2 text-sm font-medium">
            <Badge
              tone={course.is_archived ? "warm" : course.is_published ? "neutral" : "warm"}
              className="px-2 py-1"
            >
              {course.is_archived ? "Archived" : course.is_published ? "Published" : "Draft"}
            </Badge>
          </dd>
        </div>
      </dl>

      {course.prerequisites && (
        <div className="mt-6 rounded-lg border border-border bg-surface-secondary p-4">
          <dt className="text-xs font-semibold uppercase tracking-[0.12em] text-muted mb-2">
            Prerequisites
          </dt>
          <dd className="text-sm leading-relaxed text-ink">{course.prerequisites}</dd>
        </div>
      )}

      {course.learning_outcomes && (
        <div className="mt-6 rounded-lg border border-border bg-surface-secondary p-4">
          <dt className="text-xs font-semibold uppercase tracking-[0.12em] text-muted mb-2">
            What you will learn
          </dt>
          <dd className="text-sm leading-relaxed text-ink">{course.learning_outcomes}</dd>
        </div>
      )}

      {course.resources && (
        <div className="mt-6 rounded-lg border border-border bg-surface-secondary p-4">
          <dt className="text-xs font-semibold uppercase tracking-[0.12em] text-muted mb-2">
            Resources and references
          </dt>
          <dd className="text-sm leading-relaxed text-ink">{course.resources}</dd>
        </div>
      )}
    </section>
  );
}
