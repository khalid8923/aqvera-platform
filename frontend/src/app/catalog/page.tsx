"use client";

import React, { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { ListSkeleton } from "@/components/Skeleton";
import { Alert } from "@/components/Alert";
import { Field, inputClasses } from "@/components/Field";
import { useAuth } from "@/components/AuthContext";
import { ACADEMIC_SECTIONS, getSectionByDomain } from "@/lib/sections";
import { formatDate } from "@/lib/format";
import type { Course } from "@/lib/types";
import { ArrowRightIcon, BookIcon, SearchIcon } from "@/components/Icons";

export default function CatalogPage() {
  return (
    <Suspense
      fallback={
        <Shell>
          <PageContainer>
            <div className="mb-8 h-28 animate-pulse rounded bg-surface motion-reduce:animate-none" />
            <ListSkeleton count={5} />
          </PageContainer>
        </Shell>
      }
    >
      <CatalogContent />
    </Suspense>
  );
}

function CatalogContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [courses, setCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState(searchParams.get("q") ?? "");
  const [domain, setDomain] = useState(searchParams.get("domain") ?? "all");

  const loadCourses = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await apiFetch("/api/courses/public?limit=500");
      if (!res.ok) throw new Error("We could not load the public course catalog.");
      setCourses((await res.json()) as Course[]);
    } catch (loadError) {
      setError(
        loadError instanceof Error ? loadError.message : "We could not load the public course catalog."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        setLoading(true);
        setError(null);
        const res = await apiFetch("/api/courses/public?limit=500");
        if (!res.ok) throw new Error("We could not load the public course catalog.");
        const data = (await res.json()) as Course[];
        if (!cancelled) setCourses(data);
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "We could not load the public course catalog."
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

  const filteredCourses = useMemo(() => {
    const query = search.trim().toLowerCase();
    return courses
      .filter((course) => {
        if (!query) return true;
        return [course.title, course.course_code, course.description, course.semester]
          .filter(Boolean)
          .some((value) => value!.toLowerCase().includes(query));
      })
      .filter((course) => (domain === "all" ? true : course.subject_domain === domain))
      .sort(
        (a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
      );
  }, [courses, domain, search]);

  const hasCourses = courses.length > 0;
  const filtersActive = search.trim().length > 0 || domain !== "all";

  if (isLoading) {
    return (
      <Shell>
        <PageContainer>
          <div className="mb-8 h-28 animate-pulse rounded bg-surface motion-reduce:animate-none" />
          <ListSkeleton count={5} />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="Sign in to browse the public course catalog and enroll in courses." />
      </Shell>
    );
  }

  if (loading) {
    return (
      <Shell>
        <PageContainer>
          <ListSkeleton count={5} />
        </PageContainer>
      </Shell>
    );
  }

  let body: React.ReactNode;
  if (!hasCourses) {
    body = (
      <EmptyState
        icon={<BookIcon size={22} />}
        title="No published courses yet"
        description="Published courses appear here once course owners publish them for discovery."
        action={
          <Button onClick={() => router.push("/courses")}>
            Go to my courses
          </Button>
        }
      />
    );
  } else if (filteredCourses.length === 0) {
    body = (
      <EmptyState
        icon={<SearchIcon size={22} />}
        title="No courses match your filters"
        description="Try a different search term or academic section."
        action={
          <Button
            variant="secondary"
            onClick={() => {
              setSearch("");
              setDomain("all");
            }}
          >
            Clear filters
          </Button>
        }
      />
    );
        } else {
          body = (
            <>
              <p className="mb-3 text-sm text-muted" aria-live="polite">
                Showing {filteredCourses.length} of {courses.length}{" "}
                {courses.length === 1 ? "course" : "courses"} published
              </p>
              <div className="grid gap-4 sm:grid-cols-1 lg:grid-cols-2 xl:grid-cols-3">
                {filteredCourses.map((course) => {
                  const section = getSectionByDomain(course.subject_domain ?? "");
                  return (
                    <article
                      key={course.id}
                      className="rounded-xl border border-border bg-white p-5 hover:border-baby-blue/50 hover:shadow-sm transition-all duration-200"
                    >
                      <div className="flex flex-col gap-4">
                        <div className="min-w-0">
                          <h2 className="font-editorial text-lg font-semibold text-ink">
                            <Link
                              href={`/courses/${course.id}`}
                              className="underline-offset-4 hover:text-ink hover:underline truncate block"
                            >
                              {course.title}
                            </Link>
                          </h2>
                          <p className="mt-1 text-xs text-muted">
                            {[
                              course.course_code,
                              section?.label ?? course.subject_domain,
                              course.semester,
                            ]
                              .filter(Boolean)
                              .join(" · ") || "No course details yet"}
                          </p>
                          {course.description ? (
                            <p className="mt-2 line-clamp-2 text-sm text-muted">{course.description}</p>
                          ) : null}
                          <div className="mt-2 flex flex-wrap gap-2 text-xs text-muted">
                            {course.difficulty_level ? (
                              <span>
                                {course.difficulty_level.charAt(0).toUpperCase() +
                                  course.difficulty_level.slice(1)}
                              </span>
                            ) : null}
                            {course.estimated_hours != null ? (
                              <span>{course.estimated_hours} hours</span>
                            ) : null}
                            <span>Published {formatDate(course.updated_at)}</span>
                          </div>
                        </div>

                        <div className="pt-2 border-t border-border">
                          <Link
                            href={`/courses/${course.id}`}
                            className="flex-1 inline-flex h-9 items-center justify-center gap-1.5 rounded-md border border-border px-3 text-sm font-medium text-ink transition-colors hover:bg-surface"
                          >
                            View syllabus
                            <ArrowRightIcon size={14} />
                          </Link>
                        </div>
                      </div>
                    </article>
                  );
                })}
              </div>
            </>
          );
        }

  return (
    <Shell>
      <PageContainer>
        <PageHeader
          eyebrow="Catalog"
          title="Course Catalog"
          description="Published courses from the AQVERA community. Open a course to view its syllabus and enroll."
          actions={
            <Button onClick={() => router.push("/courses")}>
              My courses
            </Button>
          }
        />

        {error ? (
          <Alert tone="error" title="Course catalog unavailable" className="mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => void loadCourses()}
                className="font-semibold underline underline-offset-4 hover:text-ink"
              >
                Try again
              </button>
            </div>
          </Alert>
        ) : null}

        <div className="mb-6 flex flex-col gap-3 rounded-xl border border-border bg-white p-4 lg:flex-row lg:items-end">
          <Field id="catalog-search" label="Search courses" className="flex-1">
            {(props) => (
              <div className="relative">
                <SearchIcon
                  size={17}
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
                />
                <input
                  {...props}
                  type="search"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  className={`${inputClasses} pl-9`}
                  placeholder="Search by title, code, or description"
                />
              </div>
            )}
          </Field>

          <div className="flex flex-wrap items-start gap-1.5 sm:flex-row sm:items-center sm:justify-between lg:flex-1 lg:min-w-0">
            <span className="text-sm font-semibold text-ink">Academic section</span>
            <div className="flex flex-wrap gap-1.5 mt-1.5 sm:mt-0" role="tablist" aria-label="Filter by academic section">
              <Button
                variant={domain === "all" ? "primary" : "secondary"}
                size="sm"
                onClick={() => setDomain("all")}
                role="tab"
                aria-selected={domain === "all"}
              >
                All sections
              </Button>
              {ACADEMIC_SECTIONS.map((section) => (
                <Button
                  key={section.domain}
                  variant={domain === section.domain ? "primary" : "secondary"}
                  size="sm"
                  onClick={() => setDomain(section.domain)}
                  role="tab"
                  aria-selected={domain === section.domain}
                >
                  {section.label}
                </Button>
              ))}
            </div>
          </div>
        </div>

        {body}

        {filtersActive && filteredCourses.length > 0 ? (
          <div className="mt-4">
            <Button
              variant="link"
              size="sm"
              onClick={() => {
                setSearch("");
                setDomain("all");
              }}
            >
              Clear filters
            </Button>
          </div>
        ) : null}
      </PageContainer>
    </Shell>
  );
}
