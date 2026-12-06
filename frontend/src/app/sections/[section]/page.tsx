"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { Button, LinkButton } from "@/components/Button";
import { CardSkeletonGrid } from "@/components/Skeleton";
import { CourseFormDialog } from "@/components/CourseFormDialog";
import { useAuth } from "@/components/AuthContext";
import { getSectionById, getSectionTopics } from "@/lib/sections";
import { formatRelativeTime } from "@/lib/format";
import type { Course } from "@/lib/types";
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  BookIcon,
  PlusIcon,
  SectionIcon,
} from "@/components/Icons";

export default function SectionPage() {
  const params = useParams();
  const sectionId = typeof params.section === "string" ? params.section : "";
  const section = getSectionById(sectionId);
  const topics = getSectionTopics(sectionId);
  const { apiFetch, isAuthenticated, isLoading: authLoading } = useAuth();
  const [courses, setCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formOpen, setFormOpen] = useState(false);

  const loadCourses = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      const res = await apiFetch("/api/courses?limit=500");
      if (!res.ok) throw new Error("We could not load courses for this section.");
      const data = (await res.json()) as Course[];
      setCourses(data);
      setError("");
    } catch (loadError) {
      setError(
        loadError instanceof Error
          ? loadError.message
          : "We could not load courses for this section."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch, isAuthenticated, setCourses]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch("/api/courses?limit=500");
        if (!res.ok) throw new Error("We could not load courses for this section.");
        const data = (await res.json()) as Course[];
        if (!cancelled) {
          setCourses(data);
          setError("");
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "We could not load courses for this section."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, isAuthenticated]);

  function retryLoad() {
    setLoading(true);
    void loadCourses();
  }

  const sectionCourses = useMemo(() => {
    if (!section) return [];
    return courses
      .filter((course) => !course.is_archived && course.subject_domain === section.domain)
      .sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime());
  }, [courses, section]);

  const otherSections = useMemo(() => {
    if (!section) return [];
    return courses
      .filter(
        (course) =>
          !course.is_archived &&
          course.subject_domain &&
          course.subject_domain !== section.domain
      )
      .slice(0, 3);
  }, [courses, section]);

  if (!section) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <EmptyState
            icon={<BookIcon size={22} />}
            title="Section not found"
            description="The academic section you requested does not exist. Browse the academic library to find the right section."
            action={
              <LinkButton href="/sections">
                <ArrowLeftIcon size={16} />
                Back to academic sections
              </LinkButton>
            }
          />
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="6xl">
        <div className="mb-5">
          <Link
            href="/sections"
            className="inline-flex items-center gap-1.5 text-sm text-muted transition-colors hover:text-ink"
          >
            <ArrowLeftIcon size={15} />
            Academic sections
          </Link>
        </div>

        <PageHeader
          eyebrow="Academic section"
          title={section.label}
          description={section.description}
          meta={
            !loading ? (
              <p className="text-sm text-muted">
                {sectionCourses.length} active{" "}
                {sectionCourses.length === 1 ? "course" : "courses"} in this section
              </p>
            ) : null
          }
          actions={
            <>
              <LinkButton href={`/courses?domain=${section.domain}`} variant="secondary">
                Browse course library
                <ArrowRightIcon size={16} />
              </LinkButton>
              {isAuthenticated ? (
                <Button onClick={() => setFormOpen(true)}>
                  <PlusIcon size={17} />
                  Create course
                </Button>
              ) : null}
            </>
          }
        />

        {error ? (
          <Alert tone="error" title="Courses unavailable" className="mb-8">
            <div className="flex flex-wrap items-center gap-3">
              <span>{error}</span>
              <button
                type="button"
                onClick={retryLoad}
                className="font-semibold underline underline-offset-4 hover:text-blue-deep"
              >
                Try again
              </button>
            </div>
          </Alert>
        ) : null}

        <section aria-labelledby="section-courses-heading">
          <div className="mb-4 flex items-end justify-between gap-4">
            <div>
              <h2
                id="section-courses-heading"
                className="font-editorial text-2xl font-semibold text-ink"
              >
                Courses in this section
              </h2>
              <p className="mt-1 text-sm text-muted">
                Your courses are grouped by the academic section chosen when they were created.
              </p>
            </div>
          </div>

          {authLoading || (isAuthenticated && loading) ? (
            <CardSkeletonGrid count={3} />
          ) : !isAuthenticated ? (
            <EmptyState
              icon={<SectionIcon id={section.id} size={22} />}
              title="Sign in to see your courses"
              description="Your course library is private. Sign in to see the courses you have added to this section."
              action={
                <>
                  <LinkButton href="/login">Sign in</LinkButton>
                  <LinkButton href="/register" variant="secondary">
                    Create an account
                  </LinkButton>
                </>
              }
            />
          ) : sectionCourses.length === 0 ? (
            <EmptyState
              icon={<BookIcon size={22} />}
              title={`No courses in ${section.label} yet`}
              description="Create a course in this section to connect materials, notes, and study activity."
              action={
                <Button onClick={() => setFormOpen(true)}>
                  <PlusIcon size={17} />
                  Create a course in this section
                </Button>
              }
            />
          ) : (
            <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {sectionCourses.map((course) => (
                <li key={course.id}>
                  <Link
                    href={`/courses/${course.id}`}
                    className="group flex h-full flex-col rounded-xl border border-border bg-white p-5 transition-colors hover:border-blue/40"
                  >
                    <div className="mb-4 flex items-start justify-between gap-3">
                      <span className="flex h-9 w-9 items-center justify-center rounded-md bg-surface-secondary text-blue-deep">
                        <SectionIcon id={section.id} size={18} />
                      </span>
                      <span className="text-xs text-muted">
                        {formatRelativeTime(course.updated_at)}
                      </span>
                    </div>
                    <h3 className="font-editorial text-lg font-semibold leading-snug text-ink">
                      {course.title}
                    </h3>
                    <p className="mt-1 text-xs text-muted">
                      {[course.course_code, course.semester].filter(Boolean).join(" · ") ||
                        "No course details yet"}
                    </p>
                    {course.description ? (
                      <p className="mt-2 line-clamp-2 text-sm leading-relaxed text-muted">
                        {course.description}
                      </p>
                    ) : null}
                    <span className="mt-auto flex items-center gap-1 pt-5 text-xs font-semibold text-blue-deep">
                      Open course
                      <ArrowRightIcon
                        size={14}
                        className="transition-transform group-hover:translate-x-0.5 motion-reduce:transition-none"
                      />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        {topics.length > 0 ? (
          <section aria-labelledby="section-topics-heading" className="mt-12 border-t border-border pt-10">
            <h2
              id="section-topics-heading"
              className="font-editorial text-2xl font-semibold text-ink"
            >
              Topic areas in {section.label}
            </h2>
            <p className="mt-1 max-w-2xl text-sm text-muted">
              Use these topic areas to describe what a course covers. Selecting one searches your
              course library for matching titles and descriptions.
            </p>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              {topics.map((topic) => (
                <Link
                  key={topic.label}
                  href={`/courses?domain=${section.domain}&q=${encodeURIComponent(topic.label)}`}
                  className="group rounded-xl border border-border bg-white p-5 transition-colors hover:border-blue/40"
                >
                  <div className="flex items-start justify-between gap-3">
                    <h3 className="font-editorial text-lg font-semibold text-ink">
                      {topic.label}
                    </h3>
                    <ArrowRightIcon
                      size={16}
                      className="mt-1 shrink-0 text-muted transition-transform group-hover:translate-x-0.5 motion-reduce:transition-none"
                    />
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-muted">{topic.description}</p>
                </Link>
              ))}
            </div>
          </section>
        ) : null}

        {otherSections.length > 0 ? (
          <section aria-labelledby="other-courses-heading" className="mt-12 border-t border-border pt-10">
            <div className="mb-4 flex items-end justify-between gap-4">
              <h2
                id="other-courses-heading"
                className="font-editorial text-2xl font-semibold text-ink"
              >
                Recently updated in other sections
              </h2>
              <Link
                href="/courses"
                className="shrink-0 text-sm font-medium text-blue-deep underline-offset-4 hover:text-ink hover:underline"
              >
                All courses
              </Link>
            </div>
            <ul className="divide-y divide-border overflow-hidden rounded-xl border border-border bg-white">
              {otherSections.map((course) => (
                <li key={course.id}>
                  <Link
                    href={`/courses/${course.id}`}
                    className="flex items-center justify-between gap-4 px-5 py-4 transition-colors hover:bg-surface/60"
                  >
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-medium text-ink">
                        {course.title}
                      </span>
                      <span className="mt-0.5 block text-xs text-muted">
                        {course.subject_domain?.replaceAll("_", " ") || "Uncategorized"}
                      </span>
                    </span>
                    <ArrowRightIcon size={16} className="shrink-0 text-muted" />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        ) : null}
      </PageContainer>

      {formOpen ? (
        <CourseFormDialog
          defaultDomain={section.domain}
          onClose={() => setFormOpen(false)}
          onSaved={(course) => setCourses((current) => [course, ...current])}
        />
      ) : null}
    </Shell>
  );
}
