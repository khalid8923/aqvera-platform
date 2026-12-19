"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import { ClockIcon } from "@/components/Icons";

interface EduCourseCurriculumProps {
  modules: Array<{
    module: { id: number; title: string; description?: string | null; order_index: number; course_id: number; estimated_hours?: number | null };
    topics: Array<{
      id: number;
      title: string;
      description?: string | null;
      module_id?: number | null;
      lessons: Array<{
        id: number;
        title: string;
        content_type: string;
        order_index: number;
        estimated_minutes?: number | null;
        is_published: boolean;
      }>;
    }>;
  }>;
  totalLessons: number;
  isOwner?: boolean;
  className?: string;
}

export function EduCourseCurriculum({
  modules,
  totalLessons,
  isOwner = false,
  className,
}: EduCourseCurriculumProps) {
  return (
    <section className={cn("space-y-5", className)}>
      <h2 className="font-editorial text-2xl font-semibold text-ink">
        Syllabus
      </h2>
      <p className="text-sm text-muted">
        {totalLessons} lesson{totalLessons === 1 ? "" : "s"} across{" "}
        {modules.length} module{modules.length === 1 ? "" : "s"}.
      </p>

      {modules.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border bg-surface px-6 py-12 text-center">
          <p className="text-sm font-medium text-ink">No modules recorded yet</p>
          <p className="mx-auto mt-2 max-w-sm text-sm text-muted">
            Lessons appear here once they are added to this course.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {modules.map((item) => (
            <div key={item.module.id} className="rounded-xl border border-border bg-surface overflow-hidden">
              <div className="border-b border-border bg-surface px-5 py-4 flex items-center justify-between gap-3">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                    Module {item.module.order_index + 1}
                  </span>
                  <h3 className="mt-1 font-editorial text-lg font-semibold text-ink">
                    {item.module.title}
                  </h3>
                  {item.module.description && (
                    <p className="mt-1 text-sm text-muted">{item.module.description}</p>
                  )}
                </div>
                {isOwner ? (
                  <button className="text-xs font-medium text-blue-deep hover:underline">
                    Edit module
                  </button>
                ) : null}
              </div>
              <div className="space-y-4 p-4">
                {item.topics.length === 0 ? (
                  <div className="rounded-xl border border-dashed border-border bg-surface px-6 py-8 text-center">
                    <p className="text-sm font-medium text-ink">No topics in this module yet</p>
                  </div>
                ) : (
                  item.topics.map((topic) => (
                    <div key={topic.id} className="rounded-xl border border-border bg-surface overflow-hidden">
                      <div className="border-b border-border bg-surface px-5 py-3">
                        <div className="flex items-center justify-between gap-3">
                          <div>
                            <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                              {topic.title}
                            </span>
                            {topic.description && (
                              <p className="mt-1 text-sm text-muted">{topic.description}</p>
                            )}
                          </div>
                          {isOwner ? (
                            <button className="text-xs font-medium text-blue-deep hover:underline">
                              Add lesson
                            </button>
                          ) : null}
                        </div>
                      </div>
                      <ul className="divide-y divide-border">
                        {topic.lessons.length === 0 ? (
                          <li className="px-5 py-4 text-sm text-muted">
                            No lessons in this topic yet.
                          </li>
                        ) : (
                          topic.lessons.map((lesson) => (
                            <li key={lesson.id} className="px-5 py-4">
                              <a
                                href="#"
                                className="min-w-0 flex items-center justify-between gap-3 text-sm font-medium text-ink underline-offset-4 hover:text-blue-deep hover:underline sm:group"
                              >
                                <div className="min-w-0 flex items-center gap-2">
                                  <span className="min-w-0 truncate">{lesson.title}</span>
                                  {lesson.estimated_minutes != null && (
                                    <span className="flex items-center gap-1 text-[10px] text-muted">
                                      <ClockIcon size={10} />
                                      {lesson.estimated_minutes} min
                                    </span>
                                  )}
                                </div>
                                <span className="shrink-0 text-muted/50 group-hover:text-blue-deep">
                                  &rsaquo;
                                </span>
                              </a>
                            </li>
                          ))
                        )}
                      </ul>
                    </div>
                  ))
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
