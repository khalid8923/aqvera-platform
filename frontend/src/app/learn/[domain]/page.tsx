"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { CompassIcon, SparkIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { DomainDetail } from "@/lib/api";
import { CoverageBadge } from "@/components/CoverageBadge";
import { DifficultyBadge } from "@/components/DifficultyBadge";

export default function DomainLandingPage() {
  const { key } = useParams() as { key: string };
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  void (async () => {
    if (!isAuthenticated) return;
    try {
      const [domRes, resRes] = await Promise.all([
        api.getDomain(key),
        api.getLatestDiagnosticResult(key).catch(() => null),
      ]);
      setDomain(domRes);
      if (resRes) setResult(resRes);
    } catch (loadError) {
      setError(
        loadError instanceof Error
          ? loadError.message
          : "Could not load this field of study.",
      );
    } finally {
      setLoading(false);
    }
  })();

  const hasContent = (domain?.total_concepts ?? 0) > 0 || (domain?.verified_sources ?? 0) > 0;
  const status: "ready" | "partial" | "unavailable" = domain?.is_complete
    ? "ready"
    : hasContent
      ? "partial"
      : "unavailable";

  if (loading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="rounded-xl border border-border bg-white p-5 animate-pulse">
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
          <PageHeader
            eyebrow="Discover"
            title="Sign in to start learning"
            description="Sign in to diagnose your level and follow a personalized path."
          />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to continue</h2>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <LinkButton href="/register">Create account</LinkButton>
              <LinkButton variant="secondary" href="/login">Sign in</LinkButton>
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

  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow={`Discover · ${domain.label}`}
          title={domain.label}
          description={domain.description ?? "Explore this field of knowledge through a personalized AI-guided journey."}
          actions={
            <div className="flex items-center gap-2">
              <CoverageBadge
                status={status}
                label={
                  status === "ready"
                    ? "Ready to learn"
                    : status === "partial"
                      ? "Partially supported"
                      : "Not yet available"
                }
              />
              <DifficultyBadge level="universal" />
            </div>
          }
        />

        {error ? (
          <Alert tone="error" title="Unable to load field" className="mb-6">
            {error}
          </Alert>
        ) : null}

        <section className="mb-10 rounded-xl border border-border bg-white p-6">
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
              <div className="rounded-lg border border-border bg-white p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Assessed level</p>
                <p className="mt-1 font-editorial text-lg font-semibold text-ink">{result.level}</p>
              </div>
              <div className="rounded-lg border border-border bg-white p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Concepts assessed</p>
                <p className="mt-1 font-editorial text-lg font-semibold text-ink">{result.assessed_count}</p>
              </div>
              <div className="rounded-lg border border-border bg-white p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Strengths</p>
                <p className="mt-1 text-sm text-muted">{result.strengths.join(", ") || "—"}</p>
              </div>
              <div className="rounded-lg border border-border bg-white p-4">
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
      </PageContainer>
    </Shell>
  );
}
