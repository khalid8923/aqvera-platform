"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Badge } from "@/components/Badge";
import { Button, LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Skeleton } from "@/components/Skeleton";
import { useAuth } from "@/components/AuthContext";
import { getSectionByDomain } from "@/lib/sections";
import type { Course, Lesson, Topic, Module } from "@/lib/types";
import {
  ArrowLeftIcon,
  BookIcon,
  ChevronRightIcon,
  ClockIcon,
  LockIcon,
  PlayIcon,
  PlusIcon,
} from "@/components/Icons";
import { CourseFormDialog } from "@/components/CourseFormDialog";
import { TopicFormDialog } from "@/components/TopicFormDialog";
import { LessonFormDialog } from "@/components/LessonFormDialog";
import { ModuleFormDialog } from "@/components/ModuleFormDialog";
import { EduCourseDetailsHeader } from "@/components/EduCourseDetailsHeader";
import { EduModuleAccordion } from "@/components/EduModuleAccordion";
import { EduLearningProgress } from "@/components/EduLearningProgress";
import { AiTutorPane } from "@/components/AiTutorPane";

export default function CourseWorkspacePage() {
  const params = useParams();
  const router = useRouter();
  const courseId = Number(typeof params.id === "string" ? params.id : "");
  const validId = Number.isInteger(courseId) && courseId > 0;
  const { apiFetch, isAuthenticated, isLoading, user } = useAuth();
  const userId = user?.id ?? null;
  const [course, setCourse] = useState<Course | null>(null);
  const [modules, setModules] = useState<Module[]>([]);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [allLessons, setAllLessons] = useState<Lesson[]>([]);
  const [progress, setProgress] = useState<{
    status: string;
    enrollmentId: number | null;
    lessons: Array<{ lesson_id: number; status: string; completed_at: string | null }>;
  } | null>(null);
  const [loading, setLoading] = useState(validId);
  const [error, setError] = useState("");
  const [enrolling, setEnrolling] = useState(false);
  const [publishing, setPublishing] = useState<number | null>(null);

  // Authoring dialogs (owner only)
  const [courseFormOpen, setCourseFormOpen] = useState(false);
  const [moduleFormOpen, setModuleFormOpen] = useState(false);
  const [topicFormOpen, setTopicFormOpen] = useState(false);
  const [lessonFormOpen, setLessonFormOpen] = useState(false);
  const [editingLesson, setEditingLesson] = useState<Lesson | null>(null);
  const [lessonTopicId, setLessonTopicId] = useState<number | null>(null);
  const [editingModule, setEditingModule] = useState<Module | null>(null);

  const isOwner = course ? course.owner_id === userId : false;

  const load = useCallback(async () => {
    if (!validId) return;
    try {
      const courseRes = await apiFetch(`/api/courses/${courseId}`);
      if (!courseRes.ok) {
        throw new Error(
          courseRes.status === 404
            ? "This course could not be found. It may have been deleted."
            : "We could not load this course."
        );
      }
      const courseData = (await courseRes.json()) as Course;
      setCourse(courseData);

      const includeUnpublished = Boolean(courseData.owner_id === userId);
      const [modulesRes, topicsRes, lessonsRes, progressRes] = await Promise.all([
        apiFetch(`/api/courses/${courseId}/modules`),
        apiFetch(`/api/study/courses/${courseId}/topics`),
        apiFetch(`/api/courses/${courseId}/lessons?include_unpublished=${includeUnpublished}`),
        apiFetch(`/api/courses/${courseId}/progress`),
      ]);
      setModules(modulesRes.ok ? ((await modulesRes.json()) as Module[]) : []);
      setTopics(topicsRes.ok ? ((await topicsRes.json()) as Topic[]) : []);
      setAllLessons(
        lessonsRes.ok ? ((await lessonsRes.json()) as Lesson[]) : []
      );
      if (progressRes.ok) {
        const data = await progressRes.json();
        setProgress({
          status: data.status,
          enrollmentId: data.enrollment_id ?? null,
          lessons: data.lessons ?? [],
        });
      } else {
        setProgress({ status: "not_enrolled", enrollmentId: null, lessons: [] });
      }
      setError("");
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "We could not load this course.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch, courseId, userId, validId]);

  useEffect(() => {
    if (!isAuthenticated || !validId) return;
    let cancelled = false;
    void (async () => {
      try {
        await load();
      } catch {
        // load() already sets error state.
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, courseId, isAuthenticated, load, userId, validId]);

  function retryLoad() {
    setLoading(true);
    void load();
  }

  const syllabus = useMemo(() => {
    const visibleLessons = isOwner ? allLessons : allLessons.filter((l) => l.is_published);

    const lessonsByTopic = new Map<number, Lesson[]>();
    for (const lesson of visibleLessons) {
      const list = lessonsByTopic.get(lesson.topic_id) ?? [];
      list.push(lesson);
      lessonsByTopic.set(lesson.topic_id, list);
    }
    for (const list of lessonsByTopic.values()) {
      list.sort((a, b) => a.order_index - b.order_index || a.id - b.id);
    }

    const topicsByModule = new Map<number | null, Topic[]>();
    for (const topic of topics) {
      if (!lessonsByTopic.has(topic.id)) continue;
      const list = topicsByModule.get(topic.module_id ?? null) ?? [];
      list.push(topic);
      topicsByModule.set(topic.module_id ?? null, list);
    }
    for (const list of topicsByModule.values()) {
      list.sort((a, b) => a.order_index - b.order_index || a.id - b.id);
    }

    return modules
      .filter((module) => topicsByModule.has(module.id) && topicsByModule.get(module.id)!.length > 0)
      .sort((a, b) => a.order_index - b.order_index || a.id - b.id)
      .map((module) => ({
        module,
        topics: (topicsByModule.get(module.id) ?? []).map((topic) => ({
          topic,
          lessons: lessonsByTopic.get(topic.id) ?? [],
        })),
      }));
  }, [modules, topics, allLessons, isOwner]);

  const allLessonList = useMemo(() => {
    return isOwner ? allLessons : allLessons.filter((l) => l.is_published);
  }, [allLessons, isOwner]);
  const firstLesson = allLessonList[0];

  const enrolled = progress?.status === "active";
  const totalLessons = allLessonList.length;

  const completedLessons = progress?.lessons.filter((l) => l.status === "completed").length ?? 0;
  const courseProgress = totalLessons > 0 ? (completedLessons / totalLessons) * 100 : 0;

  async function handleEnroll() {
    if (!course) return;
    setEnrolling(true);
    try {
      const res = await apiFetch("/api/courses/enrollments", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ course_id: course.id }),
      });
      if (!res.ok) throw new Error("We could not enroll you in this course.");
      const enrolled = (await res.json()) as { id: number };
      setProgress((current) => ({
        ...(current ?? { status: "not_enrolled", enrollmentId: null, lessons: [] }),
        status: "active",
        enrollmentId: enrolled.id,
      }));
      setError("");
      await load();
      const target = firstLesson ? `/courses/${course.id}/lessons/${firstLesson.id}` : `/courses/${course.id}`;
      void router.push(target);
    } catch (enrollError) {
      setError(
        enrollError instanceof Error ? enrollError.message : "We could not enroll you in this course."
      );
    } finally {
      setEnrolling(false);
    }
  }

  async function handlePublish() {
    if (!course) return;
    setPublishing(course.id);
    try {
      const res = await apiFetch(
        `/api/courses/${course.id}/${course.is_published ? "unpublish" : "publish"}`,
        { method: "POST" }
      );
      if (!res.ok) throw new Error("We could not update the course visibility.");
      await load();
    } catch (publishError) {
      setError(
        publishError instanceof Error ? publishError.message : "We could not update the course visibility."
      );
    } finally {
      setPublishing(null);
    }
  }

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="5xl">
          <Skeleton className="mb-8 h-32 w-full rounded-xl" />
          <div className="grid gap-5 sm:grid-cols-2">
            <Skeleton className="h-48 rounded-xl" />
            <Skeleton className="h-48 rounded-xl" />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="This workspace could not finish loading. Retry to reconnect." />
      </Shell>
    );
  }

  if (!validId) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <EmptyState
            icon={<BookIcon size={22} />}
            title="Course address not valid"
            description="The course address in this link is not valid. Open the course from your library instead."
            action={<LinkButton href="/courses" variant="secondary">Back to course library</LinkButton>}
          />
        </PageContainer>
      </Shell>
    );
  }

  if (loading) {
    return (
      <Shell>
        <PageContainer width="5xl">
          <Skeleton className="mb-8 h-32 w-full rounded-xl" />
          <div className="grid gap-5 sm:grid-cols-2">
            <Skeleton className="h-48 rounded-xl" />
            <Skeleton className="h-48 rounded-xl" />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (error || !course) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <EmptyState
            icon={<BookIcon size={22} />}
            title="Course unavailable"
            description={error || "This course could not be found."}
            action={
              <>
                <Button variant="secondary" onClick={retryLoad}>Try again</Button>
                <LinkButton href="/courses" variant="secondary">Back to course library</LinkButton>
              </>
            }
          />
        </PageContainer>
      </Shell>
    );
  }

  const section = getSectionByDomain(course.subject_domain ?? "");

  return (
    <Shell>
      <PageContainer width="5xl">
        <div className="mb-5">
          <Link
            href="/courses"
            className="inline-flex items-center gap-1.5 text-sm text-muted transition-colors hover:text-ink"
          >
            <ArrowLeftIcon size={15} />
            Course library
          </Link>
        </div>

        <EduCourseDetailsHeader
          course={course}
          sectionLabel={section?.label ?? null}
          enrolled={enrolled}
          onEnroll={handleEnroll}
          enrolling={enrolling}
          onContinue={
            firstLesson
              ? () => {
                  void router.push(`/courses/${course.id}/lessons/${firstLesson.id}`);
                }
              : undefined
          }
          isOwner={isOwner}
          onPublish={handlePublish}
          publishing={publishing}
          onEdit={() => setCourseFormOpen(true)}
        />

        {/* Progress overview */}
        <section className="mt-8 rounded-xl border border-border bg-surface p-6">
          <div className="flex items-center justify-between gap-4 mb-4">
            <div>
              <h2 className="font-editorial text-xl font-semibold text-ink">Your progress</h2>
              <p className="text-sm text-muted">
                {completedLessons} of {totalLessons} lesson{totalLessons === 1 ? "" : "s"} completed
              </p>
            </div>
            <EduLearningProgress value={courseProgress} label="Course progress" className="w-48" />
          </div>
        </section>

        {/* Course authoring (owners only) */}
        {isOwner && !course.is_archived ? (
          <section aria-labelledby="course-authoring-heading" className="mt-10">
            <div className="mb-4 flex items-end justify-between gap-3 flex-wrap">
              <div>
                <h2 id="course-authoring-heading" className="font-editorial text-xl font-semibold text-ink">
                  Course authoring
                </h2>
                <p className="mt-1 text-sm text-muted">
                  Organize modules, topics and lessons, and write actual lesson content.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Button onClick={() => setModuleFormOpen(true)}>
                  <PlusIcon size={16} />
                  Add module
                </Button>
              </div>
            </div>
            {modules.length === 0 ? (
              <div className="rounded-xl border border-dashed border-border bg-surface px-6 py-12 text-center">
                <p className="text-sm font-medium text-ink">No modules yet</p>
                <p className="mx-auto mt-1 max-w-sm text-sm leading-relaxed text-muted">
                  Add a module to begin organizing topics and lessons for this course.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {modules.map((module) => {
                  const moduleNumber = module.order_index + 1;
                  return (
                    <div key={module.id} className="rounded-xl border border-border bg-surface overflow-hidden">
                      <div className="flex items-center justify-between border-b border-border bg-surface px-5 py-3">
                        <div>
                          <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                            Module {moduleNumber}
                          </span>
                          <span className="ml-2 font-editorial text-lg font-semibold text-ink">{module.title}</span>
                          {module.description ? (
                            <p className="mt-1 text-sm text-muted">{module.description}</p>
                          ) : null}
                          {module.estimated_hours != null ? (
                            <span className="mt-2 inline-flex items-center gap-1 text-xs text-muted">
                              <ClockIcon size={12} />
                              {module.estimated_hours} hours estimated
                            </span>
                          ) : null}
                        </div>
                        <div className="flex items-center gap-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              setEditingModule(module);
                              setModuleFormOpen(true);
                            }}
                          >
                            Edit module
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              setTopicFormOpen(true);
                            }}
                          >
                            <PlusIcon size={14} />
                            Add topic
                          </Button>
                        </div>
                      </div>
                      <div className="p-4 border-t border-border">
                        <p className="text-sm text-muted">Use the Syllabus section below to add topics and lessons to this module.</p>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        ) : null}

        {/* Syllabus */}
        <section aria-labelledby="syllabus-heading" className={isOwner ? "mt-10" : "mt-6"}>
          <div className="mb-4 flex items-end justify-between gap-3">
            <div>
              <h2 id="syllabus-heading" className="font-editorial text-2xl font-semibold text-ink">
                Syllabus
              </h2>
              <p className="mt-1 text-sm text-muted">
                {totalLessons} lesson{totalLessons === 1 ? "" : "s"} across{" "}
                {modules.filter((m) => syllabus.some((s) => s.module.id === m.id)).length} module{modules.length === 1 ? "" : "s"}.
              </p>
            </div>
          </div>
          {totalLessons === 0 ? (
            <div className="rounded-xl border border-dashed border-border bg-surface px-6 py-12 text-center">
              {course.is_archived ? (
                <>
                  <p className="text-sm font-medium text-ink">This course is archived.</p>
                  <p className="mx-auto mt-1 max-w-sm text-sm leading-relaxed text-muted">
                    No lessons are available while the course is archived.
                  </p>
                </>
              ) : (
                <>
                  <p className="text-sm font-medium text-ink">No lessons recorded yet</p>
                  <p className="mx-auto mt-1 max-w-sm text-sm leading-relaxed text-muted">
                    Lessons appear here once they are added to this course.
                  </p>
                </>
              )}
            </div>
          ) : (
            <div className="space-y-4">
              {syllabus.map((item) => (
                <EduModuleAccordion
                  key={item.module.id}
                  module={item.module}
                  topics={item.topics.map((t) => t.topic)}
                  lessons={item.topics.flatMap((t) => t.lessons)}
                  isOwner={isOwner}
                  onEditModule={() => {
                    setEditingModule(item.module);
                    setModuleFormOpen(true);
                  }}
                  onAddTopic={() => {
                    setLessonTopicId(0);
                    setModuleFormOpen(false);
                    setTopicFormOpen(true);
                  }}
                  onEditLesson={(lesson) => {
                    setLessonTopicId(lesson.topic_id);
                    setEditingLesson(lesson);
                    setLessonFormOpen(true);
                  }}
                />
              ))}
            </div>
          )}
        </section>

        {/* AI Tutor — course context */}
        <section aria-labelledby="ai-tutor-heading" className="mt-10">
          <div className="mb-4 flex items-end justify-between gap-3">
            <div>
              <h2 id="ai-tutor-heading" className="font-editorial text-xl font-semibold text-ink">
                AI Tutor
              </h2>
              <p className="mt-1 text-sm text-muted">
                Ask about this course. The tutor knows your course, domain, and learning context.
              </p>
            </div>
          </div>
          <AiTutorPane
            courseId={course.id}
            domainKey={course.subject_domain ?? "general"}
            domainLabel={section?.label ?? course.subject_domain ?? "General"}
            topic={course.title}
          />
        </section>

        {courseFormOpen ? (
          <CourseFormDialog
            initial={course}
            onClose={() => {
              setCourseFormOpen(false);
              void load();
            }}
            onSaved={(updated) => {
              setCourse(updated);
              setCourseFormOpen(false);
            }}
          />
        ) : null}

        {moduleFormOpen ? (
          <ModuleFormDialog
            courseId={course.id}
            initial={editingModule}
            onClose={() => {
              setModuleFormOpen(false);
              setEditingModule(null);
            }}
            onSaved={(module) => {
              setModuleFormOpen(false);
              setEditingModule(null);
              setModules((current) => {
                const existing = current.findIndex((m) => m.id === module.id);
                if (existing >= 0) {
                  const next = [...current];
                  next[existing] = module;
                  return next;
                }
                return [...current, module];
              });
            }}
          />
        ) : null}

        {topicFormOpen ? (
          <TopicFormDialog
            courseId={course.id}
            onClose={() => setTopicFormOpen(false)}
            onSaved={(topic) => {
              setTopicFormOpen(false);
              setTopics((current) => [...current, topic]);
              void load();
            }}
          />
        ) : null}

        {lessonFormOpen ? (
          <LessonFormDialog
            courseId={course.id}
            topicId={lessonTopicId ?? undefined}
            initial={editingLesson}
            onClose={() => {
              setLessonFormOpen(false);
              setEditingLesson(null);
              setLessonTopicId(null);
            }}
            onSaved={(lesson) => {
              setLessonFormOpen(false);
              setEditingLesson(null);
              setLessonTopicId(null);
              setAllLessons((current) => {
                const existing = current.findIndex((l) => l.id === lesson.id);
                if (existing >= 0) {
                  const next = [...current];
                  next[existing] = lesson;
                  return next;
                }
                return [...current, lesson];
              });
              void load();
            }}
          />
        ) : null}
      </PageContainer>
    </Shell>
  );
}
