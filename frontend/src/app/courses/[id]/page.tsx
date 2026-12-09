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
    
    // Group lessons by topic_id
    const lessonsByTopic = new Map<number, Lesson[]>();
    for (const lesson of visibleLessons) {
      const list = lessonsByTopic.get(lesson.topic_id) ?? [];
      list.push(lesson);
      lessonsByTopic.set(lesson.topic_id, list);
    }
    for (const list of lessonsByTopic.values()) {
      list.sort((a, b) => a.order_index - b.order_index || a.id - b.id);
    }
    
    // Group topics by module_id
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
    
    // Build syllabus: modules with topics and lessons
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
        <AuthRequired description="Sign in to open this course workspace, its lessons, and track your progress." />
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

        <PageHeader
          eyebrow={section?.label ?? "Course workspace"}
          title={course.title}
          description={course.description || "No course description has been added yet."}
          meta={
            <div className="flex flex-wrap items-center gap-2 text-sm text-muted">
              <span>
                {[
                  course.course_code,
                  course.university,
                  course.department,
                  course.semester,
                ]
                  .filter(Boolean)
                  .join(" · ") || "No course details yet"}
              </span>
              {course.is_archived ? <Badge tone="warm">Archived</Badge> : null}
              {!course.is_archived && isOwner ? (
                <Badge
                  tone={course.is_published ? "neutral" : "warm"}
                >
                  {course.is_published ? "Published" : "Draft"}
                </Badge>
              ) : null}
            </div>
          }
          actions={
            <>
              {!enrolled ? (
                <Button onClick={handleEnroll} loading={enrolling} disabled={enrolling}>
                  <PlayIcon size={16} />
                  Start learning
                </Button>
              ) : (
                <Button
                  onClick={() => {
                    const target = firstLesson ? `/courses/${course.id}/lessons/${firstLesson.id}` : `/courses/${course.id}`;
                    void router.push(target);
                  }}
                >
                  <PlayIcon size={16} />
                  Continue learning
                </Button>
              )}
              <LinkButton href="/notes" variant="secondary" size="sm">
                <BookIcon size={16} />
                Notes
              </LinkButton>
              {!course.is_archived && isOwner ? (
                <>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => {
                      setCourseFormOpen(true);
                    }}
                  >
                    <span>Edit course</span>
                  </Button>
                  <Button
                    onClick={handlePublish}
                    loading={publishing === course.id}
                    disabled={publishing === course.id}
                  >
                    {course.is_published ? (
                      <>
                        <LockIcon size={15} />
                        Unpublish
                      </>
                    ) : (
                      <>
                        <LockIcon size={15} fill="white" />
                        Publish
                      </>
                    )}
                  </Button>
                </>
              ) : null}
            </>
          }
        />

        <section aria-labelledby="course-details-heading" className="rounded-xl border border-border bg-white p-6">
          <h2
            id="course-details-heading"
            className="text-xs font-semibold uppercase tracking-[0.14em] text-muted"
          >
            About this course
          </h2>
          <dl className="mt-4 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: "Section", value: section?.label ?? course.subject_domain ?? "General" },
              { label: "Content language", value: course.primary_language === "ar" ? "Arabic" : "English" },
              {
                label: "Difficulty",
                value:
                  course.difficulty_level === "beginner"
                    ? "Beginner"
                    : course.difficulty_level === "intermediate"
                    ? "Intermediate"
                    : course.difficulty_level === "advanced"
                    ? "Advanced"
                    : "Not set",
              },
              {
                label: "Estimated time",
                value:
                  course.estimated_hours != null
                    ? `${course.estimated_hours} hours`
                    : "Not set",
              },
              {
                label: "Teaching format",
                value:
                  course.teaching_format === "self_paced"
                    ? "Self-paced"
                    : course.teaching_format === "instructor_led"
                    ? "Instructor-led"
                    : course.teaching_format === "hybrid"
                    ? "Hybrid"
                    : "Not set",
              },
            ].map((item) => (
              <div key={item.label}>
                <dt className="text-xs text-muted">{item.label}</dt>
                <dd className="mt-1 text-sm font-medium text-ink">{item.value}</dd>
              </div>
            ))}
          </dl>

          {course.prerequisites ? (
            <div className="mt-6">
              <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-muted mb-2">
                Prerequisites
              </h3>
              <p className="text-sm leading-relaxed text-ink">{course.prerequisites}</p>
            </div>
          ) : null}

          {course.learning_outcomes ? (
            <div className="mt-6">
              <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-muted mb-2">
                What you will learn
              </h3>
              <p className="text-sm leading-relaxed text-ink">{course.learning_outcomes}</p>
            </div>
          ) : null}

          {course.resources ? (
            <div className="mt-6">
              <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-muted mb-2">
                Resources and references
              </h3>
              <p className="text-sm leading-relaxed text-ink">{course.resources}</p>
            </div>
          ) : null}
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
              <div className="rounded-xl border border-dashed border-border bg-white px-6 py-12 text-center">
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
                    <div key={module.id} className="rounded-xl border border-border bg-white overflow-hidden">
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
            <div className="rounded-xl border border-dashed border-border bg-white px-6 py-12 text-center">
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
                <div key={item.module.id} className="rounded-xl border border-border bg-white overflow-hidden">
                  <div className="border-b border-border bg-surface px-5 py-4">
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                          Module {item.module.order_index + 1}
                        </span>
                        <h3 className="mt-1 font-editorial text-lg font-semibold text-ink">{item.module.title}</h3>
                        {item.module.description ? (
                          <p className="mt-1 text-sm text-muted">{item.module.description}</p>
                        ) : null}
                        {item.module.estimated_hours != null ? (
                          <span className="mt-2 inline-flex items-center gap-1 text-xs text-muted">
                            <ClockIcon size={12} />
                            {item.module.estimated_hours} hours estimated
                          </span>
                        ) : null}
                      </div>
                      {isOwner ? (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => {
                            setEditingModule(item.module);
                            setModuleFormOpen(true);
                          }}
                        >
                          Edit module
                        </Button>
                      ) : null}
                    </div>
                  </div>
                  <div className="space-y-4 p-4">
                    {item.topics.length === 0 ? (
                      <div className="rounded-xl border border-dashed border-border bg-white px-6 py-12 text-center">
                        <p className="text-sm font-medium text-ink">No topics in this module yet</p>
                        <p className="mx-auto mt-1 max-w-sm text-sm leading-relaxed text-muted">
                          Add a topic to begin organizing lessons for this module.
                        </p>
                        {isOwner && (
                          <Button className="mt-4" onClick={() => {
                            setLessonTopicId(item.topics[0]?.topic.id ?? 0);
                            setModuleFormOpen(false);
                            setTopicFormOpen(true);
                          }}>
                            Add topic
                          </Button>
                        )}
                      </div>
                    ) : (
                      item.topics.map((topicItem) => (
                        <div key={topicItem.topic.id} className="rounded-xl border border-border bg-white overflow-hidden">
                          <div className="border-b border-border bg-surface px-5 py-3">
                            <div className="flex items-center justify-between gap-3">
                              <div>
                                <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                                  {topicItem.topic.title}
                                </span>
                                {topicItem.topic.description ? (
                                  <p className="mt-1 text-sm text-muted">{topicItem.topic.description}</p>
                                ) : null}
                              </div>
                              {isOwner ? (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={() => {
                                    setLessonTopicId(topicItem.topic.id);
                                    setEditingLesson(null);
                                    setLessonFormOpen(true);
                                  }}
                                >
                                  <PlusIcon size={14} />
                                  Add lesson
                                </Button>
                              ) : null}
                            </div>
                          </div>
                          <ul className="divide-y divide-border">
                            {topicItem.lessons.length === 0 ? (
                              <li className="px-5 py-4 text-sm text-muted">
                                No lessons in this topic yet. Add the first lesson to start building it.
                              </li>
                            ) : (
                              topicItem.lessons.map((lesson) => (
                                <li key={lesson.id} className="px-5 py-4">
                                  <div className="flex items-center justify-between gap-3">
                                    <Link
                                      href={`/courses/${course.id}/lessons/${lesson.id}`}
                                      className="min-w-0 flex items-center gap-3 text-sm font-medium text-ink underline-offset-4 hover:text-ink hover:underline sm:group"
                                    >
                                      <span className="min-w-0 truncate">{lesson.title}</span>
                                      {!lesson.is_published && isOwner ? (
                                        <Badge tone="neutral">
                                          Draft
                                        </Badge>
                                      ) : null}
                                      {lesson.estimated_minutes != null ? (
                                        <span className="flex items-center gap-1 text-xs text-muted">
                                          <ClockIcon size={12} />
                                          {lesson.estimated_minutes} min
                                        </span>
                                      ) : null}
                                    </Link>
                                    {isOwner ? (
                                      <Button
                                        variant="ghost"
                                        size="sm"
                                        onClick={() => {
                                          setLessonTopicId(lesson.topic_id);
                                          setEditingLesson(lesson);
                                          setLessonFormOpen(true);
                                        }}
                                        aria-label={`Edit ${lesson.title}`}
                                      >
                                        Edit
                                      </Button>
                                    ) : null}
                                    <ChevronRightIcon size={14} className="shrink-0 text-muted/50 group-hover:text-blue-deep" />
                                  </div>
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
