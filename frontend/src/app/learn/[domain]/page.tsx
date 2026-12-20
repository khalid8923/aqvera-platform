"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { cn } from "@/lib/cn";
import {
  BookIcon,
  CompassIcon,
  SparkIcon,
  ClockIcon,
  ChevronRightIcon,
} from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { DomainDetail } from "@/lib/api";
import type { TrackRead } from "@/lib/types";
import { CoverageBadge } from "@/components/CoverageBadge";
import { DifficultyBadge } from "@/components/DifficultyBadge";
import { EduDomainHeader } from "@/components/EduDomainHeader";
import { EduDomainNavigation } from "@/components/EduDomainNavigation";
import { EduCourseCard } from "@/components/EduCourseCard";
import { EduCourseGrid } from "@/components/EduCourseGrid";
import { EduEmptyState } from "@/components/EduEmptyState";
import type { Course } from "@/lib/types";

export default function DomainLandingPage() {
  const { domain: key } = useParams() as { domain: string };
  const router = useRouter();
  const { isAuthenticated, isLoading, apiFetch } = useAuth();
  const api = useAdaptiveLearningApi();
  const apiRef = useRef(api);
  useEffect(() => {
    apiRef.current = api;
  }, [api]);
  const [domain, setDomain] = useState<DomainDetail | null>(null);
  const [result, setResult] = useState<{
    level: string;
    confidence: number;
    strengths: string[];
    weaknesses: string[];
    missing_prerequisites: string[];
    concept_levels: Record<string, string>;
    assessed_count: number;
  } | null>(null);
  const [courses, setCourses] = useState<Course[]>([]);
  const [tracks, setTracks] = useState<TrackRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let mounted = true;
    (async () => {
      if (!isAuthenticated) return;
      try {
        setLoading(true);
        const [domRes, resRes, coursesRes, tracksRes] = await Promise.all([
          apiRef.current.getDomain(key),
          apiRef.current.getLatestDiagnosticResult(key).catch(() => null),
          apiFetch(`/api/courses?subject_domain=${encodeURIComponent(key)}&limit=50`),
          apiRef.current.listDomainTracks(key).catch(() => [] as TrackRead[]),
        ]);
        if (!mounted) return;
        setDomain(domRes);
        if (resRes) setResult(resRes);
        if (coursesRes.ok) setCourses((await coursesRes.json()) as Course[]);
        setTracks(tracksRes);
      } catch (loadError) {
        if (!mounted) return;
        setError(
          loadError instanceof Error
            ? loadError.message
            : "Could not load this field of study.",
        );
      } finally {
        if (!mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, [apiFetch, isAuthenticated, key]);

  const hasContent = (domain?.total_concepts ?? 0) > 0 || (domain?.verified_sources ?? 0) > 0;
  const status: "ready" | "partial" | "unavailable" = domain?.is_complete
    ? "ready"
    : hasContent
      ? "partial"
      : "unavailable";

  const startDiagnostic = async () => {
    try {
      const next = await api.startDiagnostic({
        domain_key: key,
        educational_background: "",
        self_assessment: "",
      });
      if (next.completed && next.result) {
        router.push(`/learn/${key}/path`);
      } else if (next.session_id) {
        router.push(`/learn/${key}/diagnostic/${next.session_id}`);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not start the diagnostic.",
      );
    }
  };

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="rounded-xl border border-border bg-surface p-5 animate-pulse">
            <div className="h-5 w-1/3 rounded-md bg-surface-secondary" />
            <div className="mt-4 h-4 w-1/2 rounded-md bg-surface-secondary" />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Discover" title="Workspace unavailable" />
          <div className="rounded-xl border border-dashed border-border bg-surface px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Your demo workspace could not reconnect</h2>
            <p className="mt-2 text-sm text-muted">
              Reload this page to reconnect to your private demo workspace and continue where you left off.
            </p>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <LinkButton href="/discover">Browse fields</LinkButton>
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (error || !domain) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Discover" title="Field not found" />
          <Alert tone="error" title="Unable to load field" className="mb-6">
            {error || "This field of study is not available."}
          </Alert>
          <div className="mt-6">
            <LinkButton href="/discover">Browse academic fields</LinkButton>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="7xl">
        <EduDomainHeader domain={domain} status={status} />

        <EduDomainNavigation
          domainKey={key}
          domainLabel={domain.label}
          active="overview"
        />

        {error ? (
          <Alert tone="error" title="Unable to load field" className="mb-6">
            {error}
          </Alert>
        ) : null}

        <section className="mb-10 rounded-xl border border-border bg-surface p-6">
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div>
              <h2 className="font-editorial text-xl font-semibold text-ink">
                Your starting point
              </h2>
              <p className="mt-1 text-sm text-muted">
                Before teaching you {domain.label}, AQVERA establishes your
                actual knowledge level with a short, adaptive diagnostic.
              </p>
            </div>
            <div className="flex items-end gap-3">
              <p className="mr-2 text-sm font-medium text-ink">{status === "ready" ? "Ready" : "Limited content"}</p>
              <Button
                variant={status === "ready" ? "primary" : "secondary"}
                disabled={status === "unavailable"}
                onClick={startDiagnostic}
                className="whitespace-nowrap"
              >
                <SparkIcon size={16} className="mr-2" />
                {status === "unavailable"
                  ? "Not enough content yet"
                  : result
                    ? "Continue your path"
                    : "Start diagnostic"}
              </Button>
            </div>
          </div>

          {result ? (
            <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-lg border border-border bg-surface p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Assessed level</p>
                <p className="mt-1 font-editorial text-lg font-semibold text-ink">{result.level}</p>
              </div>
              <div className="rounded-lg border border-border bg-surface p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Concepts assessed</p>
                <p className="mt-1 font-editorial text-lg font-semibold text-ink">{result.assessed_count}</p>
              </div>
              <div className="rounded-lg border border-border bg-surface p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Strengths</p>
                <p className="mt-1 text-sm text-muted">{result.strengths.join(", ") || "—"}</p>
              </div>
              <div className="rounded-lg border border-border bg-surface p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Missing prerequisites</p>
                <p className="mt-1 text-sm text-muted">{result.missing_prerequisites.join(", ") || "none"}</p>
              </div>
            </div>
          ) : null}

          {status === "unavailable" && (
            <div className="mt-6 rounded-xl border border-dashed border-border bg-orange-light/50 p-5">
              <p className="text-sm text-muted">
                This field does not yet have enough verified academic content
                for a guided learning journey. Browse other fields, or check
                back as AQVERA expands its knowledge base.
              </p>
            </div>
          )}
        </section>

        {/* Track discovery section */}
        <section className="mb-10">
          <div className="flex items-center justify-between gap-4 mb-5">
            <div>
              <h2 className="font-editorial text-xl font-semibold text-ink">
                Tracks in {domain.label}
              </h2>
              <p className="text-sm text-muted">
                Specialized programs of study within this field.
              </p>
            </div>
          </div>

          {tracks.length === 0 ? (
            <EduEmptyState
              icon={<BookIcon size={22} />}
              title="No tracks yet"
              description={`There are no tracks in ${domain.label} yet. Check back as AQVERA expands its catalog.`}
              action={
                <LinkButton href="/discover" variant="secondary">
                  Browse academic fields
                </LinkButton>
              }
            />
          ) : (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {tracks.map((track) => (
                <article
                  key={track.key}
                  className={cn(
                    "group relative flex flex-col rounded-xl border border-border bg-surface p-5 hover:border-blue/50 hover:shadow-sm transition-colors",
                    !track.is_active && "opacity-75",
                  )}
                >
                  <div className="flex-1 min-w-0">
                    <Link
                      href={`/learn/${key}/tracks/${track.key}`}
                      className="inline-block min-w-0"
                    >
                      <h3 className="font-editorial text-lg font-semibold text-ink leading-snug group-hover:text-blue-deep">
                        {track.label}
                      </h3>
                    </Link>
                    {track.description && (
                      <p className="mt-1 text-sm leading-relaxed text-muted line-clamp-2">
                        {track.description}
                      </p>
                    )}
                    <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
                      <div className="flex items-center gap-1">
                        <span className="text-muted">
                          {track.difficulty_level ?? "Not set"}
                        </span>
                      </div>
                      <Badge
                        tone="neutral"
                        className={cn("px-2 py-1", track.status === "published" ? "bg-success-light text-success border border-success/40" : "bg-surface text-muted border border-border")}
                      >
                        {track.status.charAt(0).toUpperCase() + track.status.slice(1)}
                      </Badge>
                      <div className="flex items-center gap-1">
                        <ClockIcon size={12} />
                        <span>
                          {track.estimated_hours != null
                            ? `${track.estimated_hours} hrs`
                            : "Not set"}
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="mt-4 flex items-center justify-between">
                    <span className="text-[10px] uppercase tracking-tighter text-muted">
                      {track.is_active ? "Open track" : "Coming soon"}
                    </span>
                    <ChevronRightIcon size={14} className="shrink-0 text-muted group-hover:text-blue-deep" />
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        {/* Course discovery section */}
        <section className="mb-10">
          <div className="flex items-center justify-between gap-4 mb-5">
            <div>
              <h2 className="font-editorial text-xl font-semibold text-ink">
                Courses in {domain.label}
              </h2>
              <p className="text-sm text-muted">
                Browse published courses in this field of study.
              </p>
            </div>
            <LinkButton href={`/courses?domain=${key}`} variant="secondary">
              Browse all courses
              <BookIcon size={16} className="ml-1" />
            </LinkButton>
          </div>

          {courses.length === 0 ? (
            <EduEmptyState
              icon={<BookIcon size={22} />}
              title="No courses yet"
              description={`There are no published courses in ${domain.label} yet. Check back as AQVERA expands its course catalog.`}
              action={
                <LinkButton href="/courses" variant="secondary">
                  Browse course library
                </LinkButton>
              }
            />
          ) : (
            <EduCourseGrid cols="lg">
              {courses.slice(0, 6).map((course) => (
                <EduCourseCard
                  key={course.id}
                  course={{
                    id: course.id,
                    title: course.title,
                    course_code: course.course_code,
                    subject_domain: course.subject_domain,
                    description: course.description,
                    difficulty_level: course.difficulty_level,
                    estimated_hours: course.estimated_hours,
                    is_published: course.is_published,
                    is_archived: course.is_archived,
                  }}
                />
              ))}
            </EduCourseGrid>
          )}
        </section>
      </PageContainer>
    </Shell>
  );
}
