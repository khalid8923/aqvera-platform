"use client";

import { useEffect, useMemo, useState } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { SectionCard } from "@/components/SectionCard";
import { Field, inputClasses } from "@/components/Field";
import { EmptyState } from "@/components/EmptyState";
import { Button } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { ACADEMIC_SECTIONS, FEATURED_SECTIONS } from "@/lib/sections";
import { useAuth } from "@/components/AuthContext";
import type { Course } from "@/lib/types";
import { SearchIcon } from "@/components/Icons";

export default function SectionsPage() {
  const { apiFetch, isAuthenticated } = useAuth();
  const [courses, setCourses] = useState<Course[]>([]);
  const [search, setSearch] = useState("");
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch("/api/courses?include_archived=true&limit=500");
        if (!res.ok) return;
        const data = (await res.json()) as Course[];
        if (!cancelled) setCourses(data);
      } catch {
        if (!cancelled) setLoadError("Course counts are unavailable right now.");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, isAuthenticated]);

  const counts = useMemo(() => {
    const map = new Map<string, number>();
    for (const course of courses) {
      if (course.is_archived || !course.subject_domain) continue;
      map.set(course.subject_domain, (map.get(course.subject_domain) ?? 0) + 1);
    }
    return map;
  }, [courses]);

  const query = search.trim().toLowerCase();
  const filtered = ACADEMIC_SECTIONS.filter((section) => {
    if (!query) return true;
    return (
      section.label.toLowerCase().includes(query) ||
      section.description.toLowerCase().includes(query) ||
      section.domain.toLowerCase().includes(query)
    );
  });
  const featured = filtered.filter((section) =>
    FEATURED_SECTIONS.some((item) => item.id === section.id)
  );
  const remaining = filtered.filter(
    (section) => !FEATURED_SECTIONS.some((item) => item.id === section.id)
  );

  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow="Academic library"
          title="Academic Sections"
          description="AQVERA's academic domains. Choose a section to see its courses, or use the library search to find a subject quickly."
          meta={
            <p className="text-sm text-muted">
              {ACADEMIC_SECTIONS.length} sections · {courses.filter((course) => !course.is_archived).length}{" "}
              active {courses.filter((course) => !course.is_archived).length === 1 ? "course" : "courses"}
            </p>
          }
        />

        {loadError ? (
          <Alert tone="info" className="mb-6">
            {loadError}
          </Alert>
        ) : null}

        <div className="mb-8 max-w-xl">
          <Field id="section-search" label="Search academic sections">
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
                  placeholder="Search mathematics, languages, engineering…"
                />
              </div>
            )}
          </Field>
        </div>

        <p className="mb-5 text-sm text-muted" aria-live="polite">
          {filtered.length} {filtered.length === 1 ? "section" : "sections"}
          {query ? ` matching “${search.trim()}”` : ""}
        </p>

        {filtered.length === 0 ? (
          <EmptyState
            icon={<SearchIcon size={22} />}
            title="No sections match your search"
            description="Try a broader term, such as “science”, “language”, or “business”."
            action={
              <Button variant="secondary" onClick={() => setSearch("")}>
                Clear search
              </Button>
            }
          />
        ) : (
          <div className="space-y-10">
            {featured.length > 0 ? (
              <section aria-labelledby="core-sections-heading">
                <h2
                  id="core-sections-heading"
                  className="mb-4 text-xs font-semibold uppercase tracking-[0.14em] text-muted"
                >
                  Core sections
                </h2>
                <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                  {featured.map((section) => (
                    <SectionCard
                      key={section.id}
                      section={section}
                      courseCount={counts.get(section.domain) ?? 0}
                    />
                  ))}
                </div>
              </section>
            ) : null}

            {remaining.length > 0 ? (
              <section aria-labelledby="all-sections-heading">
                <h2
                  id="all-sections-heading"
                  className="mb-4 text-xs font-semibold uppercase tracking-[0.14em] text-muted"
                >
                  {query ? "More sections" : "All academic sections"}
                </h2>
                <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                  {remaining.map((section) => (
                    <SectionCard
                      key={section.id}
                      section={section}
                      courseCount={counts.get(section.domain) ?? 0}
                    />
                  ))}
                </div>
              </section>
            ) : null}
          </div>
        )}
      </PageContainer>
    </Shell>
  );
}
