"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  ClockIcon,
  CheckCircleIcon,
  PlayIcon,
} from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";
import type { Lesson } from "@/lib/types";

interface EduLessonNavigationProps {
  courseId: number;
  currentLesson: Lesson | null;
  allLessons: Lesson[];
  lessonStatus?: string | null;
  onComplete?: () => void;
  completing?: boolean;
  className?: string;
}

export function EduLessonNavigation({
  courseId,
  currentLesson,
  allLessons,
  lessonStatus,
  onComplete,
  completing = false,
  className,
}: EduLessonNavigationProps) {
  const lessonIndex = currentLesson
    ? allLessons.findIndex((item) => item.id === currentLesson.id)
    : -1;
  const prevLesson = lessonIndex > 0 ? allLessons[lessonIndex - 1] : null;
  const nextLesson =
    lessonIndex >= 0 && lessonIndex < allLessons.length - 1
      ? allLessons[lessonIndex + 1]
      : null;

  return (
    <section className={cn("border-t border-border pt-8", className)}>
      <div className="flex flex-col sm:flex-row sm:justify-between gap-4">
        {prevLesson ? (
          <Link
            href={`/courses/${courseId}/lessons/${prevLesson.id}`}
            className="flex items-center gap-3 rounded-xl border border-border bg-surface p-4 text-ink hover:border-blue/40 transition-colors"
          >
            <ArrowLeftIcon size={16} />
            <div>
              <span className="text-xs text-muted">Previous lesson</span>
              <span className="text-sm font-semibold truncate">{prevLesson.title}</span>
            </div>
          </Link>
        ) : null}
        {nextLesson ? (
          <Link
            href={`/courses/${courseId}/lessons/${nextLesson.id}`}
            className="flex items-center gap-3 rounded-xl border border-border bg-surface p-4 text-ink hover:border-blue/40 transition-colors ml-auto sm:ml-0"
          >
            <div className="min-w-0">
              <span className="text-xs text-muted">Next lesson</span>
              <span className="text-sm font-semibold truncate">{nextLesson.title}</span>
            </div>
            <ArrowRightIcon size={16} />
          </Link>
        ) : null}
      </div>

      {currentLesson && (
        <div className="mt-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs text-muted">
            <span>
              Lesson{" "}
              {lessonIndex >= 0 ? `${lessonIndex + 1} of ${allLessons.length}` : ""}
            </span>
            {currentLesson.estimated_minutes != null && (
              <span className="ml-2">
                ·
                <ClockIcon size={12} />
                {currentLesson.estimated_minutes} min read
              </span>
            )}
            {lessonStatus && lessonStatus !== "not_started" && (
              <span className="ml-3 inline-flex items-center gap-1 text-xs font-medium">
                <Badge tone="neutral" className="px-2 py-1">
                  {lessonStatus === "completed" ? "Completed" : "In progress"}
                </Badge>
              </span>
            )}
          </div>
          {onComplete ? (
            <Button
              onClick={onComplete}
              loading={completing}
              disabled={completing || lessonStatus === "completed"}
              className="whitespace-nowrap"
            >
              {lessonStatus === "completed" ? (
                <>
                  <CheckCircleIcon size={16} /> Marked complete
                </>
              ) : (
                <>
                  <PlayIcon size={16} /> Mark complete
                </>
              )}
            </Button>
          ) : null}
        </div>
      )}

      <p className="mt-6 text-xs text-muted text-center">
        Marking a lesson complete saves your progress so you can resume later.
      </p>
    </section>
  );
}
