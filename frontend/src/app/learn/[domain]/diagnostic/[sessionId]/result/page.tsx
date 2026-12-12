"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { SparkIcon, ArrowRightIcon, CompassIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { DiagnosticResultResponse } from "@/lib/api";

export default function DiagnosticResultPage() {
  const { key, sessionId } = useParams() as { key: string; sessionId: string };
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();

  const [result, setResult] = useState<DiagnosticResultResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  void (async () => {
    if (!isAuthenticated) return;
    try {
      const res = await api.getDiagnosticResult(Number(sessionId));
      setResult(res);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load diagnostic result.",
      );
    } finally {
      setLoading(false);
    }
  })();

  if (isLoading) {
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
          <PageHeader eyebrow="Diagnostic" title="Sign in to continue" />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to view your results</h2>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <LinkButton href="/register">Create account</LinkButton>
              <LinkButton variant="secondary" href="/login">Sign in</LinkButton>
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (error || !result) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Diagnostic" title="Your assessed level" />
          <Alert tone="error" title="Result unavailable" className="mb-6">
            {error || "No diagnostic result found."}
          </Alert>
          <div className="mt-6 flex flex-wrap gap-3">
            <Button variant="primary" onClick={() => router.push(`/learn/${key}/diagnostic`)}>
              <SparkIcon size={16} className="mr-2" />
              Start diagnostic
            </Button>
            <LinkButton href="/discover">Browse fields</LinkButton>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow="Diagnostic"
          title="Your assessed level"
          description={`Here is what AQVERA diagnosed about your knowledge of ${key}.`}
        />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div className="rounded-xl border border-border bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Assessed level</p>
            <p className="mt-2 font-editorial text-3xl font-semibold text-ink">{result.level}</p>
            <p className="mt-1 text-xs text-muted">
              Confidence: {Math.round(result.confidence * 100)}%
            </p>
          </div>
          <div className="rounded-xl border border-border bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Concepts assessed</p>
            <p className="mt-2 font-editorial text-3xl font-semibold text-ink">{result.assessed_count}</p>
          </div>
          <div className="rounded-xl border border-border bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Strengths</p>
            <p className="mt-1 text-sm text-muted leading-relaxed">
              {result.strengths.join(", ") || "—"}
            </p>
          </div>
          <div className="rounded-xl border border-border bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Weak areas</p>
            <p className="mt-1 text-sm text-muted leading-relaxed">
              {result.weaknesses.join(", ") || "—"}
            </p>
          </div>
          <div className="rounded-xl border border-border bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Misconceptions</p>
            <p className="mt-1 text-sm text-muted leading-relaxed">
              {result.misconceptions.join(", ") || "—"}
            </p>
          </div>
          <div className="rounded-xl border border-border bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Missing prerequisites</p>
            <p className="mt-1 text-sm text-muted leading-relaxed">
              {result.missing_prerequisites.join(", ") || "none"}
            </p>
          </div>
        </div>

        {result.missing_prerequisites.length > 0 && (
          <section className="mt-8 rounded-xl border border-orange-deep/40 bg-orange-light/50 p-5">
            <h3 className="font-editorial text-md font-semibold text-ink mb-2">Prerequisite remediation</h3>
            <p className="text-sm text-muted mb-3">
              Your personalized path will begin with these foundations before advancing.
            </p>
            <ul className="space-y-1 text-sm text-ink">
              {result.missing_prerequisites.map((p) => (
                <li key={p} className="flex items-center gap-2 list-disc pl-4">
                  <span className="text-orange-deep">•</span>{p}
                </li>
              ))}
            </ul>
          </section>
        )}

        <div className="mt-10 flex flex-wrap justify-between items-center gap-3">
          <Button
            variant="primary"
            onClick={() => router.push(`/learn/${key}/path`)}
            className="whitespace-nowrap"
          >
            <ArrowRightIcon size={16} className="mr-2" />
            Open your learning path
          </Button>
          <LinkButton variant="secondary" href="/discover">
            Browse other fields
          </LinkButton>
        </div>
      </PageContainer>
    </Shell>
  );
}
