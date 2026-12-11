"use client";

import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Alert } from "@/components/Alert";
import { EmptyState } from "@/components/EmptyState";
import { ListSkeleton } from "@/components/Skeleton";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { CourseFormDialog } from "@/components/CourseFormDialog";
import { Field, inputClasses } from "@/components/Field";
import { useAuth } from "@/components/AuthContext";
import { ACADEMIC_SECTIONS, getSectionByDomain } from "@/lib/sections";
import { formatDate } from "@/lib/format";
import type { Course } from "@/lib/types";
import {
  ArrowRightIcon,
  BookIcon,
  EditIcon,
  LockIcon,
  PlusIcon,
  SearchIcon,
  TrashIcon,
} from "@/components/Icons";

export default function CoursesPage() {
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
      <CoursesContent />
    </Suspense>
  );
}

function CoursesContent() {
  const searchParams = useSearchParams();
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [courses, setCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showArchived, setShowArchived] = useState(false);
  const [search, setSearch] = useState(searchParams.get("q") ?? "");
  const [domain, setDomain] = useState(searchParams.get("domain") ?? "all");
  const [formOpen, setFormOpen] = useState(searchParams.get("create") === "1");
  const [editing, setEditing] = useState<Course | null>(null);
  const [deleting, setDeleting] = useState<Course | null>(null);
  const [deleteLoading, setDeleteLoading] = useState(false);
  const [actionError, setActionError] = useState("");
  const [busyId, setBusyId] = useState<number | null>(null);
  const [publishing, setPublishing] = useState<number | null>(null);

  const loadCourses = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await apiFetch("/api/courses?include_archived=true&limit=500");
      if (!res.ok) throw new Error("We could not load your course library.");
      setCourses((await res.json()) as Course[]);
    } catch (loadError) {
      setError(
        loadError instanceof Error ? loadError.message : "We could not load your course library."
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
        const res = await apiFetch("/api/courses?include_archived=true&limit=500");
        if (!res.ok) throw new Error("We could not load your course library.");
        const data = (await res.json()) as Course[];
        if (!cancelled) setCourses(data);
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "We could not load your course library."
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
      .filter((course) => (showArchived ? true : !course.is_archived))
      .filter((course) => (domain === "all" ? true : course.subject_domain === domain))
      .filter((course) => {
        if (!query) return true;
        return [course.title, course.course_code, course.description, course.semester]
          .filter(Boolean)
          .some((value) => value!.toLowerCase().includes(query));
      })
      .sort((a, b) => {
        if (a.is_archived !== b.is_archived) return a.is_archived ? 1 : -1;
        return new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime();
      });
  }, [courses, domain, search, showArchived]);

  const totalActive = courses.filter((course) => !course.is_archived).length;
  const hasCourses = courses.length > 0;
  const filtersActive = search.trim().length > 0 || domain !== "all" || showArchived;

  async function handleArchive(course: Course) {
    setBusyId(course.id);
    setActionError("");
    try {
      const res = await apiFetch(`/api/courses/${course.id}/archive`, { method: "PATCH" });
      if (!res.ok) throw new Error("We could not archive this course.");
      await loadCourses();
    } catch (archiveError) {
      setActionError(
        archiveError instanceof Error ? archiveError.message : "We could not archive this course."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleDelete() {
    if (!deleting) return;
    setDeleteLoading(true);
    setActionError("");
    try {
      const res = await apiFetch(`/api/courses/${deleting.id}`, { method: "DELETE" });
      if (!res.ok) throw new Error("We could not delete this course.");
      setCourses((current) => current.filter((course) => course.id !== deleting.id));
      setDeleting(null);
    } catch (deleteError) {
      setActionError(
        deleteError instanceof Error ? deleteError.message : "We could not delete this course."
      );
    } finally {
      setDeleteLoading(false);
    }
  }

  async function handlePublish(course: Course) {
    setPublishing(course.id);
    setActionError("");
    try {
      const res = await apiFetch(
        `/api/courses/${course.id}/${course.is_published ? "unpublish" : "publish"}`,
        { method: "POST" }
      );
      if (!res.ok) throw new Error("We could not update the course visibility.");
      await loadCourses();
    } catch (publishError) {
      setActionError(
        publishError instanceof Error ? publishError.message : "We could not update the course visibility."
      );
    } finally {
      setPublishing(null);
    }
  }

  function resetFilters() {
    setSearch("");
    setDomain("all");
    setShowArchived(false);
  }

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
        <AuthRequired description="Sign in to open your course library and manage your academic courses." />
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer>
        <PageHeader
          eyebrow="Workspace"
          title="Course Library"
          description="Every course you own, with its materials, lessons, and study activity in one place."
          meta={
            !loading ? (
              <p className="text-sm text-muted">
                {totalActive} active {totalActive === 1 ? "course" : "courses"}
                {courses.length - totalActive > 0
                  ? ` · ${courses.length - totalActive} archived`
                  : ""}
              </p>
            ) : null
          }
          actions={
            <Button onClick={() => setFormOpen(true)}>
              <PlusIcon size={17} />
              Create course
            </Button>
          }
        />

        {error ? (
          <Alert tone="error" title="Course library unavailable" className="mb-6">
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

        {actionError ? (
          <Alert tone="error" className="mb-6">
            {actionError}
          </Alert>
        ) : null}

        <div className="mb-6 flex flex-col gap-3 rounded-xl border border-border bg-white p-4 lg:flex-row lg:items-end">
          <Field id="course-search" label="Search courses" className="flex-1">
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

          <div className="flex flex-wrap items-start gap-1 sm:flex-row sm:items-center sm:justify-between lg:flex-1 lg:min-w-0">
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

          <div className="flex items-center gap-2 mt-3 sm:mt-0 lg:flex-1 lg:min-w-0">
            <Button
              type="button"
              variant={showArchived ? "primary" : "secondary"}
              aria-pressed={showArchived}
              size="sm"
              onClick={() => setShowArchived((value) => !value)}
            >
              {showArchived ? "Hide archived" : "Show archived"}
            </Button>
          </div>
        </div>

        {loading ? (
          <ListSkeleton count={5} />
        ) : !hasCourses ? (
          <EmptyState
            icon={<BookIcon size={22} />}
            title="No courses yet"
            description="Create your first course to organize materials, follow lessons, and track study activity."
            action={
              <Button onClick={() => setFormOpen(true)}>
                <PlusIcon size={17} />
                Create your first course
              </Button>
            }
          />
        ) : filteredCourses.length === 0 ? (
          <EmptyState
            icon={<SearchIcon size={22} />}
            title="No courses match your filters"
            description={
              showArchived
                ? "Try a different search term or academic section."
                : "Try a different search term, section, or include archived courses."
            }
            action={
              <Button variant="secondary" onClick={resetFilters}>
                Clear filters
              </Button>
            }
          />
        ) : (
          <>
            <p className="mb-3 text-sm text-muted" aria-live="polite">
              Showing {filteredCourses.length} of {courses.length}{" "}
              {courses.length === 1 ? "course" : "courses"}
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
                        <div className="flex flex-wrap items-start gap-2">
                          <h2 className="font-editorial text-lg font-semibold text-ink min-w-0 flex-1">
                            <Link
                              href={`/courses/${course.id}`}
                              className="underline-offset-4 hover:text-ink hover:underline truncate block"
                            >
                              {course.title}
                            </Link>
                          </h2>
                          {course.is_archived ? <Badge tone="warm">Archived</Badge> : null}
                        </div>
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
                        <p className="mt-2 text-xs text-muted">
                          Updated {formatDate(course.updated_at)}
                        </p>
                      </div>

                      <div className="flex flex-col sm:flex-row gap-2 pt-2 border-t border-border">
                        <Link
                          href={`/courses/${course.id}`}
                          className="flex-1 inline-flex h-9 items-center justify-center gap-1.5 rounded-md border border-border px-3 text-sm font-medium text-ink transition-colors hover:bg-surface"
                        >
                          Open
                          <ArrowRightIcon size={14} />
                        </Link>
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => setEditing(course)}
                          aria-label={`Edit ${course.title}`}
                        >
                          <EditIcon size={15} />
                          <span className="hidden sm:inline">Edit</span>
                        </Button>
                        {!course.is_archived ? (
                          <>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => void handlePublish(course)}
                              loading={publishing === course.id}
                            >
                              {course.is_published ? (
                                <>
                                  <LockIcon size={15} />
                                  <span className="hidden sm:inline">Unpublish</span>
                                </>
                              ) : (
                                <>
                                  <LockIcon size={15} fill="white" />
                                  <span className="hidden sm:inline">Publish</span>
                                </>
                              )}
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => void handleArchive(course)}
                              loading={busyId === course.id}
                            >
                              <span className="hidden sm:inline">Archive</span>
                            </Button>
                          </>
                        ) : null}
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setDeleting(course)}
                          aria-label={`Delete ${course.title}`}
                        >
                          <TrashIcon size={15} />
                          <span className="hidden sm:inline">Delete</span>
                        </Button>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          </>
        )}

        {filtersActive && filteredCourses.length > 0 ? (
          <div className="mt-4">
            <Button variant="link" size="sm" onClick={resetFilters}>
              Clear filters
            </Button>
          </div>
        ) : null}
      </PageContainer>

      {formOpen ? (
        <CourseFormDialog
          defaultDomain={domain !== "all" ? domain : undefined}
          onClose={() => setFormOpen(false)}
          onSaved={(course) => setCourses((current) => [course, ...current])}
        />
      ) : null}

      {editing ? (
        <CourseFormDialog
          initial={editing}
          onClose={() => setEditing(null)}
          onSaved={(course) =>
            setCourses((current) =>
              current.map((item) => (item.id === course.id ? course : item))
            )
          }
        />
      ) : null}

      <ConfirmDialog
        open={Boolean(deleting)}
        onClose={() => setDeleting(null)}
        onConfirm={() => void handleDelete()}
        title="Delete course"
        description={
          deleting
            ? `“${deleting.title}” and its workspace links will be removed. This cannot be undone.`
            : "This course will be removed. This cannot be undone."
        }
        confirmLabel="Delete course"
        loading={deleteLoading}
      />
    </Shell>
  );
}
