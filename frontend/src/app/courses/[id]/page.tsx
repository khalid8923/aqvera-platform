"use client";

import { useEffect, useMemo, useState } from "react";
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
import type { Course, Lesson, Topic } from "@/lib/types";
import {
  ArrowLeftIcon,
  BookIcon,
  ChevronRightIcon,
  ClockIcon,
  PlayIcon,
} from "@/components/Icons";

interface SyllabusTopic {
  topic: Topic;
  lessons: Lesson[];
}

export default function CourseWorkspacePage() {
  const params = useParams();
  const router = useRouter();
  const courseId = Number(typeof params.id === "string" ? params.id : "");
  const validId = Number.isInteger(courseId) && courseId > 0;
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [course, setCourse] = useState<Course | null>(null);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [progress, setProgress] = useState<{ status: string } | null>(null);
  const [loading, setLoading] = useState(validId);
  const [error, setError] = useState("");
  const [enrolling, setEnrolling] = useState(false);

  useEffect(() => {
    if (!isAuthenticated || !validId) return;
    let cancelled = false;
    void (async () => {
      setLoading(true);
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
        if (cancelled) return;
        setCourse(courseData);

        const [topicsRes, lessonsRes, progressRes] = await Promise.all([
          apiFetch(`/api/study/courses/${courseId}/topics`),
          apiFetch(`/api/courses/${courseId}/lessons`),
          apiFetch(`/api/courses/${courseId}/progress`),
        ]);
        if (cancelled) return;
        setTopics(topicsRes.ok ? ((await topicsRes.json()) as Topic[]) : []);
        setLessons(lessonsRes.ok ? ((await lessonsRes.json()) as Lesson[]) : []);
        if (progressRes.ok) {
          const data = await progressRes.json();
          setProgress({ status: data.status });
        } else {
          setProgress({ status: "not_enrolled" });
        }
        setError("");
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error ? loadError.message : "We could not load this course."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, courseId, isAuthenticated, validId]);

  function retryLoad() {
    setLoading(true);
    void load();
  }

  function load() {
    void (async () => {
      try {
        const courseRes = await apiFetch(`/api/courses/${courseId}`);
        if (!courseRes.ok) throw new Error("We could not reload this course.");
        const courseData = (await courseRes.json()) as Course;
        setCourse(courseData);
        const [topicsRes, lessonsRes, progressRes] = await Promise.all([
          apiFetch(`/api/study/courses/${courseId}/topics`),
          apiFetch(`/api/courses/${courseId}/lessons`),
          apiFetch(`/api/courses/${courseId}/progress`),
        ]);
        setTopics(topicsRes.ok ? ((await topicsRes.json()) as Topic[]) : []);
        setLessons(lessonsRes.ok ? ((await lessonsRes.json()) as Lesson[]) : []);
        if (progressRes.ok) {
          const data = await progressRes.json();
          setProgress({ status: data.status });
        } else {
          setProgress({ status: "not_enrolled" });
        }
        setError("");
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : "We could not reload this course.");
      } finally {
        setLoading(false);
      }
    })();
  }

  const syllabus = useMemo<SyllabusTopic[]>(() => {
    const byTopic = new Map<number, Lesson[]>();
    for (const lesson of lessons) {
      if (!lesson.is_published) continue;
      const list = byTopic.get(lesson.topic_id) ?? [];
      list.push(lesson);
      byTopic.set(lesson.topic_id, list);
    }
    for (const list of byTopic.values()) {
      list.sort((a, b) => a.order_index - b.order_index || a.id - b.id);
    }
    return topics
      .filter((topic) => byTopic.has(topic.id))
      .sort((a, b) => a.order_index - b.order_index || a.id - b.id)
      .map((topic) => ({ topic, lessons: byTopic.get(topic.id)! }));
  }, [topics, lessons]);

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
      const firstLesson = syllabus.flatMap((s) => s.lessons)[0];
      if (firstLesson) {
        void router.push(`/courses/${course.id}/lessons/${firstLesson.id}`);
      } else {
        void router.push(`/courses/${course.id}`);
      }
    } catch (enrollError) {
      setError(
        enrollError instanceof Error
          ? enrollError.message
          : "We could not enroll you in this course."
      );
    } finally {
      setEnrolling(false);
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
  const allLessons = syllabus.flatMap((s) => s.lessons);
  const firstLesson = allLessons[0];
  const enrolled = progress?.status === "active";
  const totalLessons = allLessons.length;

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
            </div>
          }
          actions={
            <>
              {enrolled ? (
                <Button
                  onClick={() => {
                    const target = firstLesson ? `/courses/${course.id}/lessons/${firstLesson.id}` : `/courses/${course.id}`;
                    void router.push(target);
                  }}
                >
                  <PlayIcon size={16} />
                  Continue learning
                </Button>
              ) : (
                <Button onClick={handleEnroll} loading={enrolling} disabled={enrolling}>
                  <PlayIcon size={16} />
                  Start learning
                </Button>
              )}
              <LinkButton href="/notes" variant="secondary" size="sm">
                <BookIcon size={16} />
                Notes
              </LinkButton>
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

        <section aria-labelledby="syllabus-heading" className="mt-10">
          <div className="mb-4 flex items-end justify-between gap-3">
            <div>
              <h2 id="syllabus-heading" className="font-editorial text-2xl font-semibold text-ink">
                Syllabus
              </h2>
              <p className="mt-1 text-sm text-muted">
                {totalLessons} lesson{totalLessons === 1 ? "" : "s"} across{" "}
                {syllabus.length} topic{syllabus.length === 1 ? "" : "s"}.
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
                <div key={item.topic.id} className="rounded-xl border border-border bg-white overflow-hidden">
                  <div className="border-b border-border bg-surface px-5 py-3">
                    <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                      {item.topic.title}
                    </span>
                    {item.topic.description ? (
                      <p className="mt-1 text-sm text-muted">{item.topic.description}</p>
                    ) : null}
                  </div>
                  <ul className="divide-y divide-border">
                    {item.lessons.map((lesson) => (
                      <li key={lesson.id} className="px-5 py-4">
                        <div className="flex items-center justify-between gap-3">
                          <Link
                            href={`/courses/${course.id}/lessons/${lesson.id}`}
                            className="min-w-0 flex items-center gap-3 text-sm font-medium text-ink underline-offset-4 hover:text-ink hover:underline sm:group"
                          >
                            <span className="min-w-0 truncate">{lesson.title}</span>
                            {lesson.estimated_minutes != null ? (
                              <span className="flex items-center gap-1 text-xs text-muted">
                                <ClockIcon size={12} />
                                {lesson.estimated_minutes} min
                              </span>
                            ) : null}
                          </Link>
                          <ChevronRightIcon size={14} className="shrink-0 text-muted/50 group-hover:text-blue-deep" />
                        </div>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </section>
      </PageContainer>
    </Shell>
  );
}
