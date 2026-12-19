"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { ArrowLeftIcon, ArrowRightIcon, BookIcon, ClockIcon, ChevronRightIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { AiTutorPane } from "@/components/AiTutorPane";
import { cn } from "@/lib/cn";
import type { Course, Lesson } from "@/lib/types";

export default function CourseWorkspacePage() {
  const params = useParams();
  const router = useRouter();
  const courseId = Number(typeof params.id === "string" ? params.id : "");
  const lessonId = Number(typeof params.lessonId === "string" ? params.lessonId : "");
  const validIds =
    Number.isInteger(courseId) && courseId > 0 && Number.isInteger(lessonId) && lessonId > 0;
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [course, setCourse] = useState<Course | null>(null);
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [allLessons, setAllLessons] = useState<Lesson[]>([]);
  const [progress, setProgress] = useState<{
    status: string;
    enrollmentId: number | null;
    lessons: Array<{ lesson_id: number; status: string; completed_at: string | null }>;
  } | null>(null);
  const [loading, setLoading] = useState(validIds);
  const [error, setError] = useState("");
  const [completing, setCompleting] = useState(false);
  const [aiPanelOpen, setAiPanelOpen] = useState(false);

  const load = useCallback(async () => {
    if (!validIds) return;
    try {
      const [courseRes, lessonRes, lessonsRes, progressRes] = await Promise.all([
        apiFetch(`/api/courses/${courseId}`),
        apiFetch(`/api/courses/${courseId}/lessons/${lessonId}`),
        apiFetch(`/api/courses/${courseId}/lessons`),
        apiFetch(`/api/courses/${courseId}/progress`),
      ]);
      if (!courseRes.ok) throw new Error("We could not load this course.");
      const courseData = (await courseRes.json()) as Course;
      setCourse(courseData);
      if (!lessonRes.ok) {
        throw new Error(
          lessonRes.status === 404 ? "This lesson could not be found." : "We could not load this lesson."
        );
      }
      const lessonData = (await lessonRes.json()) as Lesson;
      setLesson(lessonData);
      setAllLessons(lessonsRes.ok ? ((await lessonsRes.json()) as Lesson[]) : []);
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
      setError(loadError instanceof Error ? loadError.message : "We could not open this lesson.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch, courseId, lessonId, validIds]);

  useEffect(() => {
    if (!isAuthenticated || !validIds) return;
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
  }, [apiFetch, courseId, isAuthenticated, load, validIds]);

  const lessonStatus = useMemo(() => {
    const found = progress?.lessons.find((item) => item.lesson_id === lessonId);
    return found ? found.status : "not_started";
  }, [progress, lessonId]);

  const enrolled = progress?.status === "active" && progress?.enrollmentId != null;
  const enrolledLessonId = progress?.enrollmentId ?? null;

  const lessonIndex = useMemo(() => allLessons.findIndex((item) => item.id === lessonId), [allLessons, lessonId]);
  const prevLesson = lessonIndex > 0 ? allLessons[lessonIndex - 1] : null;
  const nextLesson = lessonIndex >= 0 && lessonIndex < allLessons.length - 1 ? allLessons[lessonIndex + 1] : null;

  function retryLoad() {
    setLoading(true);
    void load();
  }

  async function handleEnroll() {
    if (!course) return;
    try {
      const res = await apiFetch("/api/courses/enrollments", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ course_id: course.id }),
      });
      if (!res.ok) throw new Error("We could not enroll you in this course.");
      const enrollment = (await res.json()) as { id: number };
      setProgress((current) => ({
        ...(current ?? { status: "not_enrolled", enrollmentId: null, lessons: [] }),
        status: "active",
        enrollmentId: enrollment.id,
      }));
      setError("");
    } catch (enrollError) {
      setError(enrollError instanceof Error ? enrollError.message : "We could not enroll you in this course.");
    }
  }

  async function handleComplete() {
    if (!enrolledLessonId) return;
    setCompleting(true);
    try {
      const res = await apiFetch(`/api/courses/enrollments/${enrolledLessonId}/lessons/${lessonId}/complete`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lesson_id: lessonId, status: "completed" }),
      });
      if (!res.ok) throw new Error("We could not record your progress.");
      await res.json();
      setProgress((current) =>
        current
          ? {
              ...current,
              lessons: current.lessons.map((item) =>
                item.lesson_id === lessonId ? { ...item, status: "completed", completed_at: new Date().toISOString() } : item
              ),
            }
          : current
      );
      setError("");
      if (nextLesson) {
        void router.push(`/courses/${courseId}/workspace/lessons/${nextLesson.id}`);
      }
    } catch (completeError) {
      setError(completeError instanceof Error ? completeError.message : "We could not record your progress.");
    } finally {
      setCompleting(false);
    }
  }

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="5xl">
          <div className="h-96 rounded-xl animate-pulse rounded bg-surface" />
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

  if (!validIds) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <EmptyState
            icon={<BookIcon size={22} />}
            title="Lesson address not valid"
            description="The lesson address in this link is not valid. Open the lesson from your course syllabus instead."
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
          <div className="h-96 rounded-xl animate-pulse rounded bg-surface" />
        </PageContainer>
      </Shell>
    );
  }

  if (error || !course || !lesson) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <EmptyState
            icon={<BookIcon size={22} />}
            title="Lesson unavailable"
            description={error || "This lesson could not be found."}
            action={
              <>
                <Button variant="secondary" onClick={retryLoad}>Try again</Button>
                {course ? (
                  <LinkButton href={`/courses/${course.id}`} variant="secondary">Back to course</LinkButton>
                ) : (
                  <LinkButton href="/courses" variant="secondary">Back to course library</LinkButton>
                )}
              </>
            }
          />
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell
      courseId={course.id}
      lessonId={lesson.id}
      lessonTitle={lesson.title}
      aiPanelOpen={aiPanelOpen}
      onAiPanelOpenChange={setAiPanelOpen}
    >
      <PageContainer width="7xl">
        <div className="mb-4 flex items-center justify-between gap-3">
          <Link
            href={`/courses/${course.id}`}
            className="inline-flex items-center gap-1.5 text-sm text-muted transition-colors hover:text-ink"
          >
            <ArrowLeftIcon size={15} />
            {course.title}
          </Link>
          <ChevronRightIcon size={14} className="shrink-0 text-muted" />
          <span className="text-sm font-medium text-ink">{lesson.title}</span>
        </div>

        <PageHeader
          eyebrow="Course workspace"
          title={lesson.title}
          description={
            lesson.content && lesson.content.trim().length > 0
              ? lesson.content.split("\n").find((line) => line.trim().length > 0)?.replace(/^#+\s*/, "") ??
                "Read the lesson content below."
              : "This lesson has no content yet."
          }
          actions={
            <>
              {!enrolled ? (
                <Button onClick={handleEnroll} disabled={!course}>
                  <BookIcon size={16} />
                  Enroll in course
                </Button>
              ) : null}
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setAiPanelOpen(true)}
                aria-label={`Ask AI tutor about ${lesson.title}`}
              >
                <ClockIcon size={16} />
                Ask AI tutor
              </Button>
            </>
          }
        />

        {error ? <Alert tone="error" className="mb-6">{error}</Alert> : null}

        {!enrolled && course ? (
          <section className="mb-8 rounded-xl border border-dashed border-border bg-surface p-6 text-center">
            <p className="text-sm font-medium text-ink">Enrol to start this lesson and track your progress.</p>
            <p className="mt-2 max-w-sm mx-auto text-sm leading-relaxed text-muted">
              Marking lessons complete helps you resume where you left off and builds your progress record.
            </p>
            <Button className="mt-5" onClick={handleEnroll} disabled={!course}>
              <BookIcon size={16} />
              Enrol in {course.title}
            </Button>
          </section>
        ) : null}

        {enrolled && lesson ? (
          <div className="grid lg:grid-cols-12 gap-8">
            {/* Main lesson content */}
            <div className="lg:col-span-8 space-y-8">
              <section aria-labelledby="lesson-content-heading" className="max-w-none">
                <div className="mb-6 flex items-end justify-between gap-3">
                  <div>
                    <h2 id="lesson-content-heading" className="font-editorial text-2xl font-semibold text-ink">
                      {lesson.title}
                    </h2>
                    <p className="mt-1 text-xs text-muted">
                      Lesson{" "}
                      {lessonIndex >= 0 ? `${lessonIndex + 1} of ${allLessons.length}` : ""}
                      {lesson.estimated_minutes != null ? ` · ${lesson.estimated_minutes} min read` : ""}
                      {lessonStatus !== "not_started" ? (
                        <span className="ml-3 inline-flex items-center gap-1 text-xs font-medium">
                          <span
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-surface text-muted border border-border"
                          >
                            {lessonStatus === "completed" ? "Completed" : "In progress"}
                          </span>
                        </span>
                      ) : null}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {prevLesson ? (
                      <Link
                        href={`/courses/${courseId}/workspace/lessons/${prevLesson.id}`}
                        className="flex items-center gap-1.5 rounded-md border border-border px-3 py-2 text-sm font-medium text-ink transition-colors hover:bg-surface hover:text-ink"
                      >
                        <ArrowLeftIcon size={14} />
                        Previous
                      </Link>
                    ) : null}
                    {nextLesson ? (
                      <Link
                        href={`/courses/${courseId}/workspace/lessons/${nextLesson.id}`}
                        className="flex items-center gap-1.5 rounded-md border border-border px-3 py-2 text-sm font-medium text-ink transition-colors hover:bg-surface hover:text-ink"
                      >
                        Next
                        <ArrowRightIcon size={14} />
                      </Link>
                    ) : null}
                    <Button onClick={handleComplete} loading={completing} disabled={completing || lessonStatus === "completed"}>
                      {lessonStatus === "completed" ? (
                        <>
                          ✓ Marked complete
                        </>
                      ) : (
                        <>
                          ▶ Mark complete
                        </>
                      )}
                    </Button>
                  </div>
                </div>
                <div className="prose-like max-w-none text-lg leading-relaxed text-ink">
                  {parseContent(lesson.content)}
                </div>
              </section>

              <section className="border-t border-border pt-8">
                <h2 className="sr-only">Lesson navigation</h2>
                <div className="flex flex-col sm:flex-row sm:justify-between gap-4">
                  {prevLesson ? (
                    <Link
                      href={`/courses/${courseId}/workspace/lessons/${prevLesson.id}`}
                      className="flex items-center gap-3 rounded-xl border border-border bg-surface p-4 text-ink hover:border-blue/40 transition-colors"
                    >
                      <ArrowLeftIcon size={16} />
                      <div>
                        <span className="text-xs text-muted">Previous lesson</span>
                        <span className="text-sm font-semibold">{prevLesson.title}</span>
                      </div>
                    </Link>
                  ) : null}
                  {nextLesson ? (
                    <Link
                      href={`/courses/${courseId}/workspace/lessons/${nextLesson.id}`}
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
              </section>
            </div>

            {/* Right sidebar: curriculum + tools */}
            <div className="lg:col-span-4 space-y-6 flex flex-col">
              <AiTutorPane
                courseId={course.id}
                lessonId={lesson.id}
                domainKey={course.subject_domain ?? "general"}
                domainLabel={
                  course.subject_domain
                    ? course.subject_domain.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())
                    : "General"
                }
                topic={lesson.title}
              />

              <section className="rounded-xl border border-border bg-surface p-5 flex-1 min-h-0 flex flex-col shadow-sm">
                <div className="flex items-center justify-between gap-3 border-b border-border bg-surface-secondary px-3 py-2.5 mb-3">
                  <BookIcon size={14} className="text-blue-deep" />
                  <span className="text-xs font-semibold uppercase tracking-[0.12em] text-blue-deep">
                    Course curriculum
                  </span>
                </div>
                <div className="flex-1 min-h-0 overflow-y-auto space-y-3">
                  {allLessons.map((l) => (
                    <div
                      key={l.id}
                      className={cn(
                        "flex items-center gap-3 px-3 py-2.5 rounded-lg border transition-colors",
                        l.id === lessonId
                          ? "border-blue bg-blue-light/30"
                          : "border-border bg-surface hover:border-blue/40 hover:bg-surface",
                      )}
                    >
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between">
                          <Link
                            href={`/courses/${courseId}/workspace/lessons/${l.id}`}
                            className="text-sm font-medium text-ink underline-offset-4 hover:text-blue-deep truncate"
                            aria-current={l.id === lessonId ? "page" : undefined}
                          >
                            {l.title}
                          </Link>
                          <span className="text-[10px] text-muted">
                            {l.estimated_minutes != null ? `${l.estimated_minutes} min` : ""}
                          </span>
                        </div>
                        <span
                          className={cn(
                            "inline-flex items-center gap-1 px-1.5 py-0 rounded text-[9px] font-medium",
                            l.is_published ? "bg-success-fill text-success-text border border-success/40" : "bg-surface text-muted border border-border",
                          )}
                        >
                          {l.is_published ? "Published" : "Draft"}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          </div>
        ) : null}
      </PageContainer>
    </Shell>
  );
}

function parseContent(content: string | null): React.ReactNode {
  if (!content) return null;
  const blocks = content.split("\n");
  return blocks.map((line, index) => {
    const trimmed = line.trim();
    if (!trimmed) return <div key={index} className="h-4" />;
    const heading = trimmed.match(/^(#{1,3})\s+(.*)$/);
    if (heading) {
      const level = heading[1].length;
      const Tag = level === 1 ? "h2" : level === 2 ? "h3" : "h4";
      return (
        <Tag key={index} className="mt-6 first:mt-0 font-semibold text-ink leading-tight">
          {heading[2]}
        </Tag>
      );
    }
    if (trimmed.startsWith("> ")) {
      return (
        <blockquote key={index} className="mt-6 first:mt-0 border-l-2 border-blue pl-4 italic text-muted">
          {trimmed.slice(2)}
        </blockquote>
      );
    }
    return (
      <p key={index} className="mt-4 first:mt-0 leading-relaxed text-ink">
        {trimmed}
      </p>
    );
  });
}
