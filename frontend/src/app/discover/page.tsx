"use client";

import { useEffect, useMemo, useState } from "react";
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
} from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import { DomainCard } from "@/components/DomainCard";

export default function DiscoverPage() {
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();
  const [domains, setDomains] = useState<{
    key: string;
    label: string;
    description: string | null;
    is_complete: boolean;
    total_concepts: number;
    verified_sources: number;
  }[]>([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await api.listDomains();
        if (!cancelled) {
          setDomains(
            res.domains.map((d) => ({
              key: d.key,
              label: d.label,
              description: d.description,
              is_complete: d.is_complete,
              total_concepts: d.total_concepts,
              verified_sources: d.verified_sources,
            })),
          );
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
  }, [api, isAuthenticated, setError]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return domains;
    return domains.filter(
      (d) =>
        d.label.toLowerCase().includes(q) ||
        (d.description ?? "").toLowerCase().includes(q) ||
        d.key.toLowerCase().includes(q),
    );
  }, [domains, query]);

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="space-y-5">
            <div className="rounded-xl border border-border bg-white p-5">
              <div className="h-5 w-1/3 animate-pulse rounded-md bg-surface-secondary" />
              <div className="mt-4 h-4 w-1/2 animate-pulse rounded-md bg-surface-secondary" />
              <div className="mt-3 h-4 w-2/4 animate-pulse rounded-md bg-surface-secondary" />
            </div>
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {[1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
                <div key={i} className="rounded-xl border border-border bg-white p-5">
                  <div className="h-10 w-10 rounded-lg bg-baby-blue/50 animate-pulse" />
                  <div className="mt-4 h-5 w-3/4 animate-pulse rounded-md bg-surface-secondary" />
                  <div className="mt-2 h-4 w-full animate-pulse rounded-md bg-surface-secondary" />
                  <div className="mt-3 h-3 w-1/2 animate-pulse rounded-md bg-surface-secondary" />
                </div>
              ))}
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader
            eyebrow="Discover"
            title="What do you want to learn?"
            description="Search any academic field to begin a personalized, AI-guided learning journey."
          />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to explore academic fields</h2>
            <p className="mt-2 max-w-sm text-sm leading-relaxed text-muted mx-auto">
              Create an account or sign in to search domains, run diagnostics, and follow a personalized learning path.
            </p>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <LinkButton href="/register">Create account</LinkButton>
              <LinkButton variant="secondary" href="/login">Sign in</LinkButton>
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow="Discover"
          title="What do you want to learn?"
          description="Search any academic field. AQVERA diagnoses your level and builds a personalized AI-guided learning path — no course creation or file upload required."
        />

        {error ? (
          <Alert tone="error" title="Catalog unavailable" className="mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => window.location.reload()}
                className="font-semibold underline underline-offset-4 hover:text-ink"
              >
                Try again
              </button>
            </div>
          </Alert>
        ) : null}

        <div className="mb-8 max-w-2xl">
          <Field id="discover-search" label="Search academic fields">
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
            {filtered.length} domain{filtered.length !== 1 ? "s" : ""}
            {query ? ` matching “${query}”` : ""}
          </p>
        </div>

        {filtered.length === 0 ? (
          <EmptyState
            icon={<SearchIcon size={22} />}
            title="No fields match your search"
            description="Try a broader term, such as “science”, “mathematics”, or “engineering”."
            action={
              <Button variant="secondary" onClick={() => setQuery("")}>
                Clear search
              </Button>
            }
          />
        ) : (
          <>
            <div className="mb-6 flex flex-wrap justify-between items-center gap-3">
              <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-muted">
                Available academic fields
              </h2>
              {query ? (
                <Button variant="secondary" size="sm" onClick={() => setQuery("")}>
                  <SparkIcon size={14} className="mr-1.5" />
                  Clear search
                </Button>
              ) : null}
            </div>

            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {filtered.map((domain) => (
                <DomainCard
                  key={domain.key}
                  domain={{
                    key: domain.key,
                    label: domain.label,
                    description: domain.description,
                    is_active: true,
                    verified_sources: domain.verified_sources,
                    ingested_sources: domain.verified_sources,
                    total_chunks: 0,
                    total_concepts: domain.total_concepts,
                    is_complete: domain.is_complete,
                  }}
                />
              ))}
            </div>

            <p className="mt-8 rounded-lg border border-border bg-surface/60 px-4 py-3 text-sm leading-relaxed text-muted">
              Coverage reflects verified academic sources and authored concept
              content in the knowledge base. Fields marked “Not yet available”
              do not have sufficient verified material for a guided learning
              journey yet.
            </p>
          </>
        )}
      </PageContainer>
    </Shell>
  );
}
