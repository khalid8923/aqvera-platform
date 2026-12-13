"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Field } from "@/components/Field";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import {
  SearchIcon,
  CompassIcon,
  SparkIcon,
  BookIcon,
} from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import { DiscoveryCourseCard, DomainDiscoveryCard } from "@/components/DiscoveryCards";
interface DomainItem {
  key: string;
  label: string;
  description: string | null;
  is_complete: boolean;
  total_concepts: number;
  verified_sources: number;
}

interface CourseItem {
  id: number;
  title: string;
  course_code?: string | null;
  subject_domain?: string | null;
  description?: string | null;
  difficulty_level?: string | null;
  estimated_hours?: number | null;
  is_published?: boolean;
  is_archived?: boolean;
  lessonCount?: number;
  moduleCount?: number;
  progress?: number | null;
}

export default function DiscoverPage() {
  const { isLoading } = useAuth();
  const api = useAdaptiveLearningApi();
  const [domains, setDomains] = useState<DomainItem[]>([]);
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [query, setQuery] = useState("");
  const [domainFilter, setDomainFilter] = useState("all");
  const [difficultyFilter, setDifficultyFilter] = useState("all");
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    let cancelled = false;
    void (async () => {
      try {
        const domData = await api.listDomains();
        const coursesRes = await fetch(`/api/courses?include_archived=true&limit=500`, {
          headers: { Authorization: `Bearer ${typeof window !== "undefined" ? localStorage.getItem("aqvera_access_token") : ""}` },
        });
        if (!cancelled) {
          setDomains(
            domData.domains.map((d: { key: string; label: string; description: string | null; is_complete: boolean; total_concepts: number; verified_sources: number }) => ({
              key: d.key,
              label: d.label,
              description: d.description,
              is_complete: d.is_complete,
              total_concepts: d.total_concepts,
              verified_sources: d.verified_sources,
            })),
          );
          if (coursesRes.ok) {
            const coursesData = await coursesRes.json();
            setCourses(
              Array.isArray(coursesData)
                ? coursesData
                : coursesData.courses || [],
            );
          }
          setError("");
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "Could not load the academic catalog.",
          );
        }
      }
    })();
    return () => {
      cancelled = true;
    };
    }, [api]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const domainOptions = useMemo(() => {
    return domains.map((d) => ({ id: d.key, label: d.label }));
  }, [domains]);

  const filteredDomains = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return domains;
    return domains.filter(
      (d) =>
        d.label.toLowerCase().includes(q) ||
        (d.description ?? "").toLowerCase().includes(q) ||
        d.key.toLowerCase().includes(q),
    );
  }, [domains, query]);

  const filteredCourses = useMemo(() => {
    const q = query.trim().toLowerCase();
    return courses.filter((c) => {
      const matchesQuery =
        !q ||
        c.title.toLowerCase().includes(q) ||
        (c.course_code ?? "").toLowerCase().includes(q) ||
        (c.description ?? "").toLowerCase().includes(q);
      const matchesDomain =
        domainFilter === "all" || c.subject_domain === domainFilter;
      const matchesDifficulty =
        difficultyFilter === "all" || c.difficulty_level === difficultyFilter;
      const isAvailable = c.is_published !== false && c.is_archived !== true;
      return matchesQuery && matchesDomain && matchesDifficulty && isAvailable;
    });
  }, [courses, query, domainFilter, difficultyFilter]);

  const domainCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    courses.forEach((c) => {
      if (c.subject_domain && c.is_published !== false && c.is_archived !== true) {
        counts[c.subject_domain] = (counts[c.subject_domain] || 0) + 1;
      }
    });
    return counts;
  }, [courses]);

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="space-y-5">
            <div className="rounded-xl border border-border bg-white p-5">
              <div className="h-5 w-1/3 animate-pulse rounded-md bg-surface-secondary" />
              <div className="mt-4 h-4 w-1/2 animate-pulse rounded-md bg-surface-secondary" />
            </div>
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {[1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
                <div key={i} className="rounded-xl border border-border bg-white p-5">
                  <div className="h-10 w-10 rounded-lg bg-baby-blue/50 animate-pulse" />
                  <div className="mt-4 h-5 w-3/4 animate-pulse rounded-md bg-surface-secondary" />
                  <div className="mt-2 h-4 w-full animate-pulse rounded-md bg-surface-secondary" />
                </div>
              ))}
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (error) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader
            eyebrow="Discover"
            title="Catalog unavailable"
          />
          <Alert tone="error" title="Catalog unavailable" className="mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => void loadData()}
                className="font-semibold underline underline-offset-4 hover:text-ink"
              >
                Try again
              </button>
            </div>
          </Alert>
        </PageContainer>
      </Shell>
    );
  }

  const hasAnyResults = filteredDomains.length > 0 || filteredCourses.length > 0;

  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow="Discover"
          title="What do you want to learn?"
          description="Explore academic domains and courses. AQVERA diagnoses your level and builds a personalized AI-guided learning path."
        />

        {error ? (
          <Alert tone="error" title="Catalog unavailable" className="mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => void loadData()}
                className="font-semibold underline underline-offset-4 hover:text-ink"
              >
                Try again
              </button>
            </div>
          </Alert>
        ) : null}

        {/* Search and filters */}
        <div className="mb-8 max-w-4xl">
          <Field id="discover-search" label="Search domains and courses">
            {(props) => (
              <div className="relative">
                <SearchIcon
                  size={17}
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
                />
                <input
                  {...props}
                  type="search"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  className="pl-9"
                  placeholder="Physics, Machine Learning, Calculus, Chemistry…"
                />
              </div>
            )}
          </Field>
          <p className="mt-2 text-xs text-muted">
            {filteredDomains.length} domain{filteredDomains.length !== 1 ? "s" : ""} ·{" "}
            {filteredCourses.length} course{filteredCourses.length !== 1 ? "s" : ""}
            {query ? ` matching “${query}”` : ""}
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Domain
            </span>
            <Button
              variant={domainFilter === "all" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setDomainFilter("all")}
            >
              All domains
            </Button>
            {domainOptions.map((d) => (
              <Button
                key={d.id}
                variant={domainFilter === d.id ? "primary" : "secondary"}
                size="sm"
                onClick={() => setDomainFilter(d.id)}
              >
                {d.label}
              </Button>
            ))}
            <span className="h-5 w-px bg-border mx-2" aria-hidden="true" />
            <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Level
            </span>
            <Button
              variant={difficultyFilter === "all" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setDifficultyFilter("all")}
            >
              All levels
            </Button>
            <Button
              variant={difficultyFilter === "beginner" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setDifficultyFilter("beginner")}
            >
              Beginner
            </Button>
            <Button
              variant={difficultyFilter === "intermediate" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setDifficultyFilter("intermediate")}
            >
              Intermediate
            </Button>
            <Button
              variant={difficultyFilter === "advanced" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setDifficultyFilter("advanced")}
            >
              Advanced
            </Button>
          </div>
        </div>

        {!hasAnyResults ? (
          <EmptyState
            icon={<SearchIcon size={22} />}
            title="No results match your filters"
            description="Try a broader search term or different filters."
            action={
              <Button variant="secondary" onClick={() => setQuery("")}>
                Clear all filters
              </Button>
            }
          />
        ) : (
          <>
            {/* Domains section */}
            <section className="mb-10">
              <div className="mb-6 flex items-center justify-between gap-3">
                <div>
                  <h2 className="font-editorial text-xl font-semibold text-ink">
                    Academic domains
                  </h2>
                  <p className="text-sm text-muted">
                    {filteredDomains.length} field{filteredDomains.length !== 1 ? "s" : ""} of study
                  </p>
                </div>
                {query && (
                  <Button variant="secondary" size="sm" onClick={() => setQuery("")}>
                    <SparkIcon size={14} className="mr-1.5" />
                    Clear search
                  </Button>
                )}
              </div>
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {filteredDomains.map((domain) => (
                  <DomainDiscoveryCard
                    key={domain.key}
                    domain={{
                      ...domain,
                      courseCount: domainCounts[domain.key] ?? 0,
                    }}
                  />
                ))}
              </div>
            </section>

            {/* Courses section */}
            <section>
              <div className="mb-6 flex items-center justify-between gap-3">
                <div>
                  <h2 className="font-editorial text-xl font-semibold text-ink">
                    Courses
                  </h2>
                  <p className="text-sm text-muted">
                    {filteredCourses.length} course{filteredCourses.length !== 1 ? "s" : ""} available
                  </p>
                </div>
                <LinkButton
                  href="/courses"
                  variant="secondary"
                >
                  Browse course library
                  <BookIcon size={16} className="ml-1" />
                </LinkButton>
              </div>
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {filteredCourses.map((course) => {
                  const domain = domains.find((d) => d.key === course.subject_domain);
                  return (
                    <DiscoveryCourseCard
                      key={course.id}
                      course={{
                        ...course,
                        pathLabel: domain?.label,
                      }}
                    />
                  );
                })}
              </div>
            </section>
          </>
        )}
      </PageContainer>
    </Shell>
  );
}
