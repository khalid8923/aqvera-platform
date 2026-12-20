"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import { BookIcon, ClockIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";

export interface CourseSummary {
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
}

interface EduCourseCardProps {
  course: CourseSummary;
  className?: string;
}

export function EduCourseCard({ course, className }: EduCourseCardProps) {
  const levelTone: Record<string, string> = {
    beginner: "bg-success-light text-success",
    intermediate: "bg-baby-blue text-baby-blue-text",
    advanced: "bg-orange-light text-orange-deep",
  };

  return (
    <Link
      href={`/courses/${course.id}`}
      className="block min-w-0"
    >
      <article
        className={cn(
          "group rounded-xl border border-border bg-surface p-5 hover:border-blue/50 hover:shadow-sm transition-colors cursor-pointer",
          className,
        )}
      >
        <div className="flex flex-col gap-3">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <h3 className="font-editorial text-lg font-semibold text-ink leading-snug group-hover:text-blue-deep">
                {course.title}
              </h3>
              {course.course_code && (
                <p className="mt-1 text-xs text-muted">{course.course_code}</p>
              )}
              {course.subject_domain && (
                <p className="mt-1 text-xs font-medium text-blue-deep">
                  {course.subject_domain}
                </p>
              )}
            </div>
            <div className="flex items-center gap-2 shrink-0">
              {course.difficulty_level ? (
                <Badge
                  tone="neutral"
                  className={cn("px-2 py-1", levelTone[course.difficulty_level] ?? "bg-surface text-muted")}
                >
                  {course.difficulty_level.charAt(0).toUpperCase() +
                    course.difficulty_level.slice(1)}
                </Badge>
              ) : null}
              {course.is_archived ? (
                <Badge tone="warm" className="px-2 py-1">
                  Archived
                </Badge>
              ) : null}
            </div>
          </div>

          {course.description && (
            <p className="text-sm leading-relaxed text-muted line-clamp-2">
              {course.description}
            </p>
          )}

          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
            <span className="flex items-center gap-1 text-xs text-muted">
              {course.moduleCount ?? 0} module{course.moduleCount === 1 ? "" : "s"}
            </span>
            <span className="flex items-center gap-1">
              <BookIcon size={12} />
              {course.lessonCount ?? 0} lesson{course.lessonCount === 1 ? "" : "s"}
            </span>
            {course.estimated_hours != null && (
              <span className="flex items-center gap-1">
                <ClockIcon size={12} />
                {course.estimated_hours} hours
              </span>
            )}
            {course.progress != null && (
              <span className="flex items-center gap-1 font-medium text-ink">
                {course.progress}% complete
              </span>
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
        </div>
      </article>
    </Link>
  );
}
