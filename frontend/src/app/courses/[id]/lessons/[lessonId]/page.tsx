"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Alert } from "@/components/Alert";
import { Badge } from "@/components/Badge";
import { Button, LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Skeleton } from "@/components/Skeleton";
import { useAuth } from "@/components/AuthContext";
import type { Course, Lesson } from "@/lib/types";
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  BookIcon,
  ChevronRightIcon,
  CheckCircleIcon,
  PlayIcon,
  SparkIcon,
} from "@/components/Icons";

interface ContentBlock {
  type: "heading" | "paragraph" | "code" | "blockquote";
  level?: 1 | 2 | 3;
  text: string;
  lang?: string;
}

function parseLessonContent(content: string | null): ContentBlock[] {
  const blocks: ContentBlock[] = [];
  if (!content) return blocks;
  const lines = content.split("\n");
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    const codeFence = line.match(/^```(\w*)\s*$/);
    if (codeFence) {
      const lang = codeFence[1] || undefined;
      const codeLines: string[] = [];
      i += 1;
      while (i < lines.length && !lines[i].match(/^```\s*$/)) {
        codeLines.push(lines[i]);
        i += 1;
      }
      i += 1;
      blocks.push({ type: "code", text: codeLines.join("\n"), lang });
      continue;
    }
    const heading = line.match(/^(#{1,3})\s+(.*)$/);
    if (heading) {
      blocks.push({ type: "heading", level: heading[1].length as 1 | 2 | 3, text: heading[2] });
      i += 1;
      continue;
    }
    if (line.startsWith("> ")) {
      const quoteLines: string[] = [line.slice(2)];
      i += 1;
      while (i < lines.length && lines[i].startsWith("> ")) {
        quoteLines.push(lines[i].slice(2));
        i += 1;
      }
      blocks.push({ type: "blockquote", text: quoteLines.join(" ") });
      continue;
    }
    if (line.trim() === "") {
      i += 1;
      continue;
    }
    const paraLines: string[] = [line];
    i += 1;
    while (
      i < lines.length &&
      lines[i].trim() !== "" &&
      !lines[i].match(/^```/) &&
      !lines[i].match(/^(#{1,3})\s/) &&
      !lines[i].startsWith("> ")
    ) {
      paraLines.push(lines[i]);
      i += 1;
    }
    blocks.push({ type: "paragraph", text: paraLines.join(" ") });
  }
  return blocks;
}

export default function LessonPage() {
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
  const [blocks, setBlocks] = useState<ContentBlock[]>([]);
  const [loading, setLoading] = useState(validIds);
  const [error, setError] = useState("");
  const [completing, setCompleting] = useState(false);
  const [aiPanelOpen, setAiPanelOpen] = useState(false);

  const loadLessons = useCallback(async () => {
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
      setBlocks(parseLessonContent(lessonData.content));
      setAllLessons(lessonsRes.ok ? ((await lessonsRes.json()) as Lesson[]) : []);
      if (progressRes.ok) {
        const data = (await progressRes.json()) as {
          status: string;
          enrollment_id: number | null;
          lessons: Array<{ lesson_id: number; status: string; completed_at: string | null }>;
        };
        setProgress({ status: data.status, enrollmentId: data.enrollment_id ?? null, lessons: data.lessons ?? [] });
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
        await loadLessons();
      } catch {
        // loadLessons already sets error state.
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, courseId, isAuthenticated, lessonId, loadLessons, validIds]);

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
    void loadLessons();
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
        void router.push(`/courses/${courseId}/lessons/${nextLesson.id}`);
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
          <Skeleton className="mb-8 h-32 w-full rounded-xl" />
          <div className="h-96 rounded-xl animate-pulse rounded bg-surface" />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="Sign in to open lessons and track your progress." />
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
          <Skeleton className="mb-8 h-32 w-full rounded-xl" />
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
      <PageContainer width="5xl">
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
          eyebrow="Lesson"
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
                  <PlayIcon size={16} />
                  Enroll in course
                </Button>
              ) : null}
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setAiPanelOpen(true)}
                aria-label={`Ask AI tutor about ${lesson.title}`}
              >
                <SparkIcon size={16} />
                Ask AI tutor
              </Button>
            </>
          }
        />

        {error ? <Alert tone="error" className="mb-6">{error}</Alert> : null}

        {!enrolled && course ? (
          <section className="mb-8 rounded-xl border border-dashed border-border bg-white p-6 text-center">
            <p className="text-sm font-medium text-ink">Enrol to start this lesson and track your progress.</p>
            <p className="mt-2 max-w-sm mx-auto text-sm leading-relaxed text-muted">
              Marking lessons complete helps you resume where you left off and builds your progress record.
            </p>
            <Button className="mt-5" onClick={handleEnroll} disabled={!course}>
              <PlayIcon size={16} />
              Enrol in {course.title}
            </Button>
          </section>
        ) : null}

        {enrolled && lesson ? (
          <div>
            <section aria-labelledby="lesson-content-heading" className="mb-8 max-w-3xl">
              <div className="mb-4 flex items-end justify-between gap-3">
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
                        <Badge tone="neutral">
                          {lessonStatus === "completed" ? "Completed" : "In progress"}
                        </Badge>
                      </span>
                    ) : null}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {prevLesson ? (
                    <Link
                      href={`/courses/${courseId}/lessons/${prevLesson.id}`}
                      className="flex items-center gap-1.5 rounded-md border border-border px-3 py-2 text-sm font-medium text-ink transition-colors hover:bg-surface hover:text-ink"
                    >
                      <ArrowLeftIcon size={14} />
                      Previous
                    </Link>
                  ) : null}
                  {nextLesson ? (
                    <Link
                      href={`/courses/${courseId}/lessons/${nextLesson.id}`}
                      className="flex items-center gap-1.5 rounded-md border border-border px-3 py-2 text-sm font-medium text-ink transition-colors hover:bg-surface hover:text-ink"
                    >
                      Next
                      <ArrowRightIcon size={14} />
                    </Link>
                  ) : null}
                  <Button onClick={handleComplete} loading={completing} disabled={completing || lessonStatus === "completed"}>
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
                </div>
              </div>
              <div className="prose-like max-w-none text-lg leading-relaxed text-ink">
                {renderBlocks(blocks)}
              </div>
            </section>

            <section aria-labelledby="lesson-nav-heading" className="border-t border-border pt-8">
              <h2 id="lesson-nav-heading" className="sr-only">Lesson navigation</h2>
              <div className="flex flex-col sm:flex-row sm:justify-between gap-4">
                {prevLesson ? (
                  <Link
                    href={`/courses/${courseId}/lessons/${prevLesson.id}`}
                    className="flex items-center gap-3 rounded-xl border border-border bg-white p-4 text-ink hover:border-blue/40 transition-colors"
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
                    href={`/courses/${courseId}/lessons/${nextLesson.id}`}
                    className="flex items-center gap-3 rounded-xl border border-border bg-white p-4 text-ink hover:border-blue/40 transition-colors ml-auto sm:ml-0"
                  >
                    <div className="min-w-0">
                      <span className="text-xs text-muted">Next lesson</span>
                      <span className="text-sm font-semibold truncate">{nextLesson.title}</span>
                    </div>
                    <ArrowRightIcon size={16} />
                  </Link>
                ) : null}
              </div>
              <p className="mt-6 text-xs text-muted text-center">
                Marking a lesson complete saves your progress so you can resume later.
              </p>
            </section>
          </div>
        ) : null}
      </PageContainer>
    </Shell>
  );
}

function renderBlocks(blocks: ContentBlock[]) {
  return blocks.map((block, index) => {
    switch (block.type) {
      case "heading":
        return (
          <div key={index} className="mt-6 first:mt-0">
            <h2 className={[block.level === 1 ? "text-2xl font-semibold" : block.level === 2 ? "text-xl font-semibold" : "text-lg font-semibold", "text-ink leading-tight"].join(" ")}>
              {block.text}
            </h2>
          </div>
        );
      case "code":
        return (
          <div key={index} className="mt-6 first:mt-0 overflow-hidden rounded-lg border border-border bg-surface-secondary">
            <pre className="p-4 text-sm font-mono text-ink overflow-x-auto"><code>{block.text}</code></pre>
          </div>
        );
      case "blockquote":
        return (
          <div key={index} className="mt-6 first:mt-0 border-l-2 border-blue pl-4 italic text-muted">{block.text}</div>
        );
      default:
        return (
          <p key={index} className={`mt-4 first:mt-0 leading-relaxed text-ink ${block.text.length > 120 ? "text-base" : ""}`}>
            {block.text}
          </p>
        );
    }
  });
}
