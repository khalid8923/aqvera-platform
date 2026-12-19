"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import {
  ArrowLeftIcon,
  ChevronRightIcon,
  ClockIcon,
  PlayIcon,
} from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";
import type { Module, Topic, Lesson } from "@/lib/types";

interface EduModuleAccordionProps {
  module: Module;
  topics: Topic[];
  lessons: Lesson[];
  isOwner?: boolean;
  onEditModule?: () => void;
  onAddTopic?: () => void;
  onEditLesson?: (lesson: Lesson) => void;
  className?: string;
}

export function EduModuleAccordion({
  module,
  topics,
  lessons,
  isOwner = false,
  onEditModule,
  onAddTopic,
  onEditLesson,
  className,
}: EduModuleAccordionProps) {
  const moduleLessons = lessons.filter((l) => l.topic_id && topics.some((t) => t.id === l.topic_id && t.module_id === module.id));
  const visibleLessons = isOwner ? moduleLessons : moduleLessons.filter((l) => l.is_published);
  const totalMinutes = visibleLessons.reduce((sum, l) => sum + (l.estimated_minutes || 0), 0);

  return (
    <div className={cn("rounded-xl border border-border bg-surface overflow-hidden", className)}>
      <div className="border-b border-border bg-surface px-5 py-4 flex items-center justify-between gap-3">
        <div>
          <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
            Module {module.order_index + 1}
          </span>
          <h3 className="mt-1 font-editorial text-lg font-semibold text-ink">
            {module.title}
          </h3>
          {module.description && (
            <p className="mt-1 text-sm text-muted">{module.description}</p>
          )}
          {module.estimated_hours != null && (
            <span className="mt-2 inline-flex items-center gap-1 text-xs text-muted">
              <ClockIcon size={12} />
              {module.estimated_hours} hours estimated
            </span>
          )}
        </div>
        {isOwner && onEditModule ? (
          <Button variant="ghost" size="sm" onClick={onEditModule}>
            Edit module
          </Button>
        ) : null}
        {isOwner && onAddTopic ? (
          <Button variant="ghost" size="sm" onClick={onAddTopic}>
            <PlayIcon size={14} className="mr-1" />
            Add topic
          </Button>
        ) : null}
      </div>
      <div className="p-4 space-y-4">
        {topics.length === 0 ? (
          <div className="rounded-xl border border-dashed border-border bg-surface px-6 py-8 text-center">
            <p className="text-sm font-medium text-ink">No topics in this module yet</p>
            <p className="mx-auto mt-2 max-w-sm text-sm text-muted">
              Add a topic to begin organizing lessons for this module.
            </p>
          </div>
        ) : (
          topics.map((topic) => {
            const topicLessons = visibleLessons.filter(
              (l) => l.topic_id === topic.id,
            );
            return (
              <div key={topic.id} className="rounded-xl border border-border bg-surface overflow-hidden">
                <div className="border-b border-border bg-surface px-5 py-3 flex items-center justify-between gap-3">
                  <div>
                    <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                      {topic.title}
                    </span>
                    {topic.description && (
                      <p className="mt-1 text-sm text-muted">{topic.description}</p>
                    )}
                  </div>
                  {isOwner && onEditLesson ? (
                    <Button variant="ghost" size="sm" onClick={() => {}}>
                      Add lesson
                    </Button>
                  ) : null}
                </div>
                <ul className="divide-y divide-border">
                  {topicLessons.length === 0 ? (
                    <li className="px-5 py-4 text-sm text-muted">
                      No lessons in this topic yet.
                    </li>
                  ) : (
                    topicLessons.map((lesson) => (
                      <li key={lesson.id} className="px-5 py-4">
                        <Link
                          href={`/courses/${module.course_id}/lessons/${lesson.id}`}
                          className="min-w-0 flex items-center justify-between gap-3 text-sm font-medium text-ink underline-offset-4 hover:text-ink hover:underline sm:group"
                        >
                          <div className="min-w-0 flex items-center gap-2">
                            <span className="min-w-0 truncate">{lesson.title}</span>
                            {!lesson.is_published && isOwner ? (
                              <Badge tone="neutral" className="px-1.5 py-0.5">
                                Draft
                              </Badge>
                            ) : null}
                            {lesson.estimated_minutes != null ? (
                              <span className="flex items-center gap-1 text-[10px] text-muted">
                                <ClockIcon size={10} />
                                {lesson.estimated_minutes} min
                              </span>
                            ) : null}
                          </div>
                          <ChevronRightIcon size={14} className="shrink-0 text-muted/50 group-hover:text-blue-deep" />
                        </Link>
                        {isOwner && onEditLesson ? (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onEditLesson(lesson)}
                            aria-label={`Edit ${lesson.title}`}
                          >
                            Edit
                          </Button>
                        ) : null}
                      </li>
                    ))
                  )}
                </ul>
              </div>
            );
          })
        )}
      </div>
      {totalMinutes > 0 && (
        <div className="border-t border-border bg-surface px-5 py-3 text-xs text-muted">
          <span className="flex items-center gap-1">
            <ClockIcon size={12} />
            {totalMinutes} min of content
          </span>
        </div>
      )}
    </div>
  );
}
