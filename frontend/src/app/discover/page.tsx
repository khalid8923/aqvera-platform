"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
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

interface TrackItem {
  key: string;
  label: string;
  description: string | null;
  order_index: number;
  is_active: boolean;
  status: string;
  difficulty_level: string | null;
  estimated_hours: number | null;
}

interface CourseItem {
  id: number;
  title: string;
  course_code?: string | null;
  subject_domain?: string | null;
  track_id?: number | null;
  domain_key?: string | null;
  description?: string | null;
  difficulty_level?: string | null;
  estimated_hours?: number | null;
  is_published: boolean;
  is_archived: boolean;
  owner_id: number;
  created_at: string;
  updated_at: string;
}

const DIFFICULTY_LEVELS = ["beginner", "intermediate", "advanced"] as const;

export default function DiscoverPage() {
  const { isLoading, isGuest } = useAuth();
  const api = useAdaptiveLearningApi();
  const apiRef = useRef(api);
  useEffect(() => {
    apiRef.current = api;
  }, [api]);
  const [domains, setDomains] = useState<DomainItem[]>([]);
  const [tracks, setTracks] = useState<TrackItem[]>([]);
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [query, setQuery] = useState("");
  const [domainFilter, setDomainFilter] = useState("all");
  const [trackFilter, setTrackFilter] = useState("all");
  const [difficultyFilter, setDifficultyFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [sort, setSort] = useState("title");
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    let cancelled = false;
    void (async () => {
      try {
        const domData = await apiRef.current.listDomains();
        const coursesRes = await apiRef.current.listPublicCourses({ skip: 0, limit: 500 });
        if (!cancelled) {
          setDomains(
            domData.domains.map((d: DomainItem) => ({
              key: d.key,
              label: d.label,
              description: d.description,
              is_complete: d.is_complete,
              total_concepts: d.total_concepts,
              verified_sources: d.verified_sources,
            })),
          );
          setCourses(coursesRes);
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
  }, []);

  const loadTracksForDomain = useCallback(async (domainKey: string) => {
    void (async () => {
      if (domainKey === "all") {
        setTracks([]);
        return;
      }
      try {
        const trackData = await apiRef.current.listDomainTracks(domainKey);
        setTracks(trackData);
      } catch {
        setTracks([]);
      }
    })();
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    void loadTracksForDomain(domainFilter);
  }, [domainFilter, loadTracksForDomain]);

  const domainOptions = useMemo(() => {
    return domains.map((d) => ({ id: d.key, label: d.label }));
  }, [domains]);

  const trackOptions = useMemo(() => {
    return tracks.map((t) => ({ id: t.key, label: t.label, key: t.key }));
  }, [tracks]);

  // Reset track filter when domain changes
  useEffect(() => {
    void (async () => {
      if (domainFilter === "all") {
        setTrackFilter("all");
      }
    })();
  }, [domainFilter]);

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

  const isPublished = (c: CourseItem) => c.is_published !== false && c.is_archived !== true;

  const filteredCourses = useMemo(() => {
    const q = query.trim().toLowerCase();
    return courses
      .filter((c) => {
        const matchesQuery =
          !q ||
          c.title.toLowerCase().includes(q) ||
          (c.course_code ?? "").toLowerCase().includes(q) ||
          (c.description ?? "").toLowerCase().includes(q);
        const matchesDomain =
          domainFilter === "all" || c.subject_domain === domainFilter || c.domain_key === domainFilter;
        const matchesTrack =
          trackFilter === "all" ||
          (c.track_id != null && tracks.some((t) => t.key === trackFilter));
        const matchesDifficulty =
          difficultyFilter === "all" || c.difficulty_level === difficultyFilter;
        const matchesStatus =
          statusFilter === "all" ||
          (statusFilter === "published" && isPublished(c)) ||
          (statusFilter === "draft" && c.is_published === false && c.is_archived !== true) ||
          (statusFilter === "archived" && c.is_archived === true);
        return matchesQuery && matchesDomain && matchesTrack && matchesDifficulty && matchesStatus;
      })
      .sort((a, b) => {
        const [field, dir] = sort.startsWith("-") ? [sort.slice(1), -1] : [sort, 1];
        const av = a[field as keyof CourseItem];
        const bv = b[field as keyof CourseItem];
        if (av == null && bv == null) return 0;
        if (av == null) return 1 * dir;
        if (bv == null) return -1 * dir;
        if (typeof av === "string" && typeof bv === "string") {
          return av.localeCompare(bv) * dir;
        }
        if (typeof av === "number" && typeof bv === "number") {
          return (av - bv) * dir;
        }
        return String(av).localeCompare(String(bv)) * dir;
      });
  }, [courses, query, domainFilter, trackFilter, tracks, difficultyFilter, statusFilter, sort]);

  const domainCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    courses.forEach((c) => {
      const domain = c.domain_key ?? c.subject_domain;
      if (domain && isPublished(c)) {
        counts[domain] = (counts[domain] || 0) + 1;
      }
    });
    return counts;
  }, [courses]);

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="space-y-5">
            <div className="rounded-xl border border-border bg-surface p-5">
              <div className="h-5 w-1/3 animate-pulse rounded-md bg-surface-secondary" />
              <div className="mt-4 h-4 w-1/2 animate-pulse rounded-md bg-surface-secondary" />
            </div>
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {[1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
                <div key={i} className="rounded-xl border border-border bg-surface p-5">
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
          <PageHeader eyebrow="Discover" title="Catalog unavailable" />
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

  const hasAnyResults =
    filteredDomains.length > 0 || filteredCourses.length > 0;

  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow="Discover"
          title="What do you want to learn?"
          description="Explore academic domains and published courses. Browse freely as a guest — no account required."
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
            {domainFilter !== "all" && (
              <>
                <span className="h-5 w-px bg-border mx-2" aria-hidden="true" />
                <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                  Track
                </span>
                <Button
                  variant={trackFilter === "all" ? "primary" : "secondary"}
                  size="sm"
                  onClick={() => setTrackFilter("all")}
                >
                  All tracks
                </Button>
                {trackOptions.map((t) => (
                  <Button
                    key={t.id}
                    variant={trackFilter === t.id ? "primary" : "secondary"}
                    size="sm"
                    onClick={() => setTrackFilter(t.id)}
                  >
                    {t.label}
                  </Button>
                ))}
              </>
            )}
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
            {DIFFICULTY_LEVELS.map((level) => (
              <Button
                key={level}
                variant={difficultyFilter === level ? "primary" : "secondary"}
                size="sm"
                onClick={() => setDifficultyFilter(level)}
              >
                {level.charAt(0).toUpperCase() + level.slice(1)}
              </Button>
            ))}
            <span className="h-5 w-px bg-border mx-2" aria-hidden="true" />
            <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Status
            </span>
            <Button
              variant={statusFilter === "all" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setStatusFilter("all")}
            >
              All
            </Button>
            <Button
              variant={statusFilter === "published" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setStatusFilter("published")}
            >
              Published
            </Button>
            <span className="h-5 w-px bg-border mx-2" aria-hidden="true" />
            <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Sort
            </span>
            <Button
              variant={sort === "title" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setSort("title")}
            >
              Name A–Z
            </Button>
            <Button
              variant={sort === "-updated_at" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setSort("-updated_at")}
            >
              Newest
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

            {/* My Learning section (guest-aware) */}
            <section className="mb-10">
              <div className="mb-6 flex items-center justify-between gap-3">
                <div>
                  <h2 className="font-editorial text-xl font-semibold text-ink">
                    My Learning
                  </h2>
                  <p className="text-sm text-muted">
                    Your active paths and progress appear here as you study.
                  </p>
                </div>
                <LinkButton href="/discover" variant="secondary">
                  Explore more fields
                </LinkButton>
              </div>
              <div className="rounded-xl border border-dashed border-border bg-surface p-8 text-center">
                <CompassIcon size={36} className="mb-4 text-muted/40" />
                <h3 className="font-editorial text-md font-semibold text-ink">
                  No active paths yet
                </h3>
                <p className="mt-2 text-sm text-muted max-w-sm mx-auto">
                  {isGuest
                    ? "Browse a domain above and start a course to track your progress as a guest."
                    : "Discover an academic field, complete a short diagnostic, and AQVERA will build your personalized learning path."}
                </p>
                <div className="mt-6">
                  <LinkButton variant="primary" href="/discover">
                    Start discovering
                  </LinkButton>
                </div>
              </div>
            </section>

            {/* Courses section */}
            <section>
              <div className="mb-6 flex items-center justify-between gap-3">
                <div>
                  <h2 className="font-editorial text-xl font-semibold text-ink">
                    Published courses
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
                  const domain =
                    domains.find((d) => d.key === course.subject_domain) ||
                    domains.find((d) => d.key === course.domain_key);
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
