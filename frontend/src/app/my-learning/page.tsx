"use client";

import { useCallback, useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { ListSkeleton } from "@/components/Skeleton";
import {
  CompassIcon,
  SparkIcon,
  ArrowRightIcon,
  AtomIcon,
  ChartIcon,
  ClockIcon,
} from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { DiagnosticResultResponse, ConceptMasteryResponse } from "@/lib/api";
import { MasteryBadge } from "@/components/MasteryBadge";
import { DifficultyBadge } from "@/components/DifficultyBadge";

export default function MyLearningPage() {
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();

  const [paths, setPaths] = useState<Array<{
    domain_key: string;
    domain_label: string;
    starting_level: string;
    status: string;
  }>>([]);
  const [diagnostics, setDiagnostics] = useState<DiagnosticResultResponse[]>([]);
  const [mastery, setMastery] = useState<ConceptMasteryResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!isAuthenticated) return;
    setLoading(true);
    try {
      // Load concept mastery (no domain filter = all).
      const masteryRes = await api.getConceptMastery();
      setMastery(masteryRes);
    } catch {
      setMastery([]);
    }
    try {
      const diagRes = await apiFetch("/api/diagnostic/result?domain_key=");
      // Intentionally not domain-scoped; latest per domain is not exposed by a list endpoint.
      // We'll rely on path storage instead.
    } catch {
      // ignore
    }
    setLoading(false);
  }, [api, apiFetch, isAuthenticated]);

  useEffect(() => {
    if (isAuthenticated) void load();
  }, [isAuthenticated, load]);

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <ListSkeleton count={4} />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="My Learning" title="Sign in to continue" />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to see your learning</h2>
            <p className="mt-2 text-sm text-muted">
              Your active paths, progress, and mastery appear here once you're signed in.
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
          eyebrow="My Learning"
          title="Your learning"
          description="Continue where you left off across the academic fields you're studying."
        />

        {error && <Alert tone="error" title="Unable to load your learning" className="mb-6">{error}</Alert>}

        {/* Continue learning */}
        <section className="mb-10" aria-labelledby="continue-heading">
          <div className="mb-4 flex items-end justify-between gap-3">
            <div>
              <h2 id="continue-heading" className="font-editorial text-xl font-semibold text-ink">
                Continue learning
              </h2>
              <p className="mt-1 text-sm text-muted">
                Pick up an active learning path.
              </p>
            </div>
            <LinkButton href="/discover">Explore more fields</LinkButton>
          </div>

          <div className="rounded-xl border border-dashed border-border bg-white p-8 text-center">
            <CompassIcon size={36} className="mb-4 text-muted/40" />
            <h3 className="font-editorial text-md font-semibold text-ink">No active paths yet</h3>
            <p className="mt-2 text-sm text-muted max-w-sm mx-auto">
              Discover an academic field, complete a short diagnostic, and AQVERA
              will build your personalized learning path.
            </p>
            <div className="mt-6">
              <LinkButton variant="primary" href="/discover">Start discovering</LinkButton>
            </div>
          </div>
        </section>

        {/* Mastery overview */}
        <section aria-labelledby="mastery-heading">
          <h2 id="mastery-heading" className="font-editorial text-xl font-semibold text-ink mb-4">
            Mastery overview
          </h2>
          {mastery.length === 0 ? (
            <EmptyState
              icon={<ChartIcon size={22} />}
              title="No mastery data yet"
              description="Complete lessons and assessments to record your mastery. It appears here as you study."
              action={
                <LinkButton href="/discover">Start discovering</LinkButton>
              }
            />
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {mastery.slice(0, 8).map((item) => (
                <div
                  key={item.concept_key}
                  className="rounded-xl border border-border bg-white p-4"
                >
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <h4 className="font-semibold text-ink truncate">
                      {item.concept_label}
                    </h4>
                    <MasteryBadge
                      state={item.mastery_state}
                      mastery={item.estimated_mastery}
                    />
                  </div>
                  <p className="text-xs text-muted">{item.difficulty_level}</p>
                  <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-surface-secondary">
                    <div
                      className="h-full rounded-full bg-orange"
                      style={{ width: `${Math.round(item.estimated_mastery * 100)}%` }}
                      role="progressbar"
                      aria-valuenow={Math.round(item.estimated_mastery * 100)}
                      aria-valuemin={0}
                      aria-valuemax={100}
                    />
                  </div>
                  <p className="mt-1 text-xs text-muted">
                    {Math.round(item.confidence * 100)}% confidence
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>
      </PageContainer>
    </Shell>
  );
}
