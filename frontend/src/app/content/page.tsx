"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Button, LinkButton } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { EmptyState } from "@/components/EmptyState";
import { Skeleton } from "@/components/Skeleton";
import { useAuth } from "@/components/AuthContext";
import type {
  Course,
  ContentGenerationDraft,
} from "@/lib/types";
import { BookIcon, ClockIcon, SparkIcon, AlertIcon } from "@/components/Icons";

interface CourseWithContent extends Course {
  pendingDrafts?: ContentGenerationDraft[];
}

export default function ContentDashboardPage() {
  const { apiFetch, isAuthenticated, isLoading, user } = useAuth();
  const [courses, setCourses] = useState<CourseWithContent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!isAuthenticated) return;
    const cancelled = false;
    setLoading(true);
    try {
      const coursesRes = await apiFetch("/api/courses", {
        headers: { "Content-Type": "application/json" },
      });
      if (!coursesRes.ok) throw new Error("We could not load your courses.");
      const courseData = (await coursesRes.json()) as Course[];
      // Only show courses the user owns (instructor workspace).
      const owned = courseData.filter((c) => c.owner_id === user?.id);
      const enriched = await Promise.all(
        owned.map(async (course) => {
          const draftsRes = await apiFetch(
            `/content/courses/${course.id}/drafts?status=pending_review`,
            { headers: { "Content-Type": "application/json" } }
          );
          const drafts =
            draftsRes.ok
              ? ((await draftsRes.json()) as ContentGenerationDraft[])
              : [];
          return {
            ...course,
            pendingDrafts: drafts,
          } as CourseWithContent;
        })
      );
      if (!cancelled) {
        setCourses(enriched);
        setError(null);
      }
    } catch (loadError) {
      if (!cancelled) {
        setError(
          loadError instanceof Error
            ? loadError.message
            : "We could not load your content dashboard."
        );
      }
    } finally {
      if (!cancelled) setLoading(false);
    }
  }, [apiFetch, isAuthenticated, user?.id]);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        await load();
      } catch {
        // load() sets error state.
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, isAuthenticated, user?.id, load]);

  function retryLoad() {
    setLoading(true);
    void load();
  }

  const pendingDraftsCount = (course: CourseWithContent) =>
    course.pendingDrafts?.length ?? 0;

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="5xl">
          <Skeleton className="mb-8 h-32 w-full rounded-xl" />
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-48 rounded-xl" />
            ))}
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired
          description="This workspace could not finish loading. Retry to reconnect."
        />
      </Shell>
    );
  }

  if (error || !user) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <EmptyState
            icon={<AlertIcon size={22} />}
            title="Content dashboard unavailable"
            description={error || "This view could not be loaded."}
            action={
              <>
                <Button variant="secondary" onClick={retryLoad}>
                  Try again
                </Button>
                <LinkButton href="/courses" variant="secondary">
                  Back to course library
                </LinkButton>
              </>
            }
          />
        </PageContainer>
      </Shell>
    );
  }

  const ownedCourses = courses.filter((c) => c.owner_id === user.id);

  return (
    <Shell>
      <PageContainer width="5xl">
        <div className="mb-6 flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
          <div>
            <PageHeader
              eyebrow="Content Studio"
              title="Instructor content dashboard"
              description={
                "Review, version, and publish learning content across your courses. AI-generated drafts require your approval before publication."
              }
            />
          </div>
          <LinkButton
            href="/courses"
            variant="secondary"
            size="sm"
          >
            <BookIcon size={16} />
            Browse courses
          </LinkButton>
        </div>

        {ownedCourses.length === 0 ? (
          <EmptyState
            icon={<BookIcon size={22} />}
            title="No courses to manage yet"
            description={
              "Create a course first, then return here to structure its modules, lessons, and content."
            }
            action={
              <LinkButton href="/courses?create=1" variant="primary">
                <span>Create your first course</span>
              </LinkButton>
            }
          />
        ) : (
          <div className="space-y-4">
            <h2 className="font-editorial text-xl font-semibold text-ink">
              Your courses
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {ownedCourses.map((course) => (
                <div
                  key={course.id}
                  className="rounded-xl border border-border bg-surface p-5"
                >
                  <div className="mb-3">
                    <Link
                      href={`/content/courses/${course.id}`}
                      className="text-sm font-medium text-ink hover:text-ink hover:underline"
                    >
                      {course.title}
                    </Link>
                    <p className="mt-1 text-xs text-muted">
                      {course.course_code ?? "No code"} ·{" "}
                      {course.subject_domain ?? "General"}
                    </p>
                    <div className="mt-3 flex items-center gap-2 text-xs">
                      <Badge
                        tone={
                          course.is_published ? "neutral" : "warm"
                        }
                      >
                        {course.is_published ? "Published" : "Draft"}
                      </Badge>
                      {course.is_archived && (
                        <Badge tone="neutral">Archived</Badge>
                      )}
                    </div>
                  </div>
                  <div className="space-y-2 text-sm">
                    <div className="flex items-center justify-between">
                      <span className="text-muted">Pending AI drafts</span>
                      <span
                        className={`font-medium ${
                          pendingDraftsCount(course) > 0
                            ? "text-orange-deep"
                            : "text-muted"
                        }`}
                      >
                        {pendingDraftsCount(course)}
                      </span>
                    </div>
                  </div>
                  <div className="mt-4 flex items-center gap-2">
                    <LinkButton
                      href={`/content/courses/${course.id}`}
                      size="sm"
                      variant="primary"
                    >
                      <SparkIcon size={14} />
                      Manage content
                    </LinkButton>
                    <LinkButton
                      href={`/courses/${course.id}`}
                      size="sm"
                      variant="secondary"
                    >
                      <ClockIcon size={14} />
                      View course
                    </LinkButton>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </PageContainer>
    </Shell>
  );
}
