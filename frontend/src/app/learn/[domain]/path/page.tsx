"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { ArrowRightIcon, CompassIcon, SparkIcon, LoaderIcon, CheckIcon, ClockIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { LearningPathResponse, PathStepResponse } from "@/lib/api";
import { MasteryBadge } from "@/components/MasteryBadge";
import { DifficultyBadge } from "@/components/DifficultyBadge";
import { cn } from "@/lib/cn";

const PATH_STORAGE_KEY_PREFIX = "aqvera_path_";

function pathKey(domainKey: string) {
  return `${PATH_STORAGE_KEY_PREFIX}${domainKey}`;
}

const STEP_LABELS: Record<string, string> = {
  learn: "Learn",
  practice: "Practice",
  assess: "Assess",
  revise: "Revise",
};

export default function LearningPathPage() {
  const { key } = useParams() as { key: string };
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();

  const [path, setPath] = useState<LearningPathResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [generating, setGenerating] = useState(false);

  const loadPath = useCallback(async () => {
    if (!key) return;
    setLoading(true);
    try {
      const saved = sessionStorage.getItem(pathKey(key));
      let pathId: number | null = null;
      if (saved) {
        try { pathId = JSON.parse(saved) as number; } catch { pathId = null; }
      }

      if (pathId) {
        try {
          const p = await api.getLearningPath(pathId);
          setPath(p);
          return;
        } catch {
          // fall through to regenerate
        }
      }

      // Generate a fresh path (requires a diagnostic result).
      const p = await api.generateLearningPath({ domain_key: key });
      sessionStorage.setItem(pathKey(key), JSON.stringify(p.path_id));
      setPath(p);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load your learning path.",
      );
    } finally {
      setLoading(false);
    }
  }, [api, key]);

  useEffect(() => {
    if (!isAuthenticated) return;
    const timer = setTimeout(() => {
      void loadPath();
    }, 0);
    return () => clearTimeout(timer);
  }, [isAuthenticated, key, loadPath]);

  const regenerate = useCallback(async () => {
    setGenerating(true);
    try {
      const p = await api.generateLearningPath({ domain_key: key });
      sessionStorage.setItem(pathKey(key), JSON.stringify(p.path_id));
      setPath(p);
      setError("");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not regenerate your path.",
      );
    } finally {
      setGenerating(false);
    }
  }, [api, key]);

  const recordOutcome = useCallback(
    async (stepId: number, mastered: boolean, score?: number) => {
      if (!path) return;
      try {
        const res = await api.recordStepOutcome(path.path_id, stepId, {
          path_id: path.path_id,
          step_id: stepId,
          mastered,
          score,
        });
        // Refresh path to reflect revisions.
        void loadPath();
        return res;
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Could not record step outcome.",
        );
      }
    },
    [api, path, loadPath],
  );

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
          <PageHeader eyebrow="Learning path" title="Sign in to continue" />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to view your path</h2>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <LinkButton href="/register">Create account</LinkButton>
              <LinkButton variant="secondary" href="/login">Sign in</LinkButton>
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (error || !path) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Learning path" title="Your learning path" />
          <Alert tone="error" title="Path unavailable" className="mb-6">
            {error || "No learning path found."}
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

  const pendingStep = path.steps.find((s) => s.status === "pending");
  const completedCount = path.steps.filter((s) => s.status === "completed").length;
  const totalSteps = path.steps.length;

  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow={`Learning path · ${path.domain_label}`}
          title={path.title}
          description={path.description ?? undefined}
          actions={
            <div className="flex items-center gap-2">
              <DifficultyBadge level={path.starting_level} />
              <Button
                variant="ghost"
                size="sm"
                onClick={regenerate}
                disabled={generating}
              >
                {generating ? <LoaderIcon size={14} className="animate-spin mr-1.5 motion-reduce:animate-none" /> : null}
                Regenerate
              </Button>
            </div>
          }
        />

        {error && (
          <Alert tone="error" title="Unable to load path" className="mb-6">
            {error}
          </Alert>
        )}

        <div className="mb-8 rounded-xl border border-border bg-white p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-editorial text-lg font-semibold text-ink">Progress</h2>
              <p className="mt-1 text-sm text-muted">
                {completedCount} of {totalSteps} steps
              </p>
            </div>
            <div className="flex items-end gap-3">
              <p className="mr-2 text-sm font-medium text-ink">
                {Math.round((completedCount / Math.max(totalSteps, 1)) * 100)}%
              </p>
              <Button variant="primary" onClick={() => pendingStep && router.push(`/learn/${key}/workspace`)}>
                {pendingStep ? `Start: ${pendingStep.concept_label ?? pendingStep.step_type}` : "Review path"}
              </Button>
            </div>
          </div>
          <div className="mt-4 h-2 w-full overflow-hidden rounded-full bg-surface-secondary">
            <div
              className="h-full rounded-full bg-orange"
              style={{ width: `${Math.round((completedCount / Math.max(totalSteps, 1)) * 100)}%` }}
              role="progressbar"
              aria-valuenow={completedCount}
              aria-valuemin={0}
              aria-valuemax={totalSteps}
            />
          </div>
        </div>

        {path.prerequisite_gaps.length > 0 && (
          <section className="mb-8 rounded-xl border border-orange-deep/40 bg-orange-light/50 p-5">
            <h3 className="font-editorial text-md font-semibold text-ink mb-2">Prerequisite gaps</h3>
            <p className="text-sm text-muted mb-3">
              Your path begins here to build the foundations you need:
            </p>
            <ul className="space-y-1 text-sm text-ink">
              {path.prerequisite_gaps.map((gap) => (
                <li key={gap} className="flex items-center gap-2 list-disc pl-4">
                  <span className="text-orange-deep">•</span>{gap}
                </li>
              ))}
            </ul>
          </section>
        )}

        <section>
          <h2 className="font-editorial text-lg font-semibold text-ink mb-4">Recommended steps</h2>
          <div className="space-y-3">
            {path.steps.map((step) => (
              <div
                key={step.step_id}
                className="rounded-xl border border-border bg-white p-5 transition-colors hover:border-blue-deep/60"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex items-center gap-2">
                    <span
                      className={cn(
                        "inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-semibold",
                        step.step_type === "assess"
                          ? "border-blue bg-blue-light text-blue-deep"
                          : step.step_type === "revise"
                            ? "border-orange-deep bg-orange-light/50 text-orange-deep"
                            : "border-border bg-white text-muted",
                      )}
                    >
                      {STEP_LABELS[step.step_type] ?? step.step_type}
                    </span>
                    <MasteryBadge state="not_started" />
                  </div>
                  <div className="flex items-center gap-2 ml-auto">
                    <DifficultyBadge level="beginner" />
                  </div>
                </div>
                <h3 className="mt-2 font-editorial text-lg font-semibold text-ink">
                  {step.concept_label ?? step.step_type.charAt(0).toUpperCase() + step.step_type.slice(1)}
                </h3>
                {step.rationale && (
                  <p className="mt-1 text-sm text-muted leading-relaxed">{step.rationale}</p>
                )}
                <div className="mt-4 flex items-center justify-between">
                  <span className="text-xs text-muted">Step {step.order_index + 1}</span>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      void recordOutcome(step.step_id, true);
                      router.push(`/learn/${key}/workspace`);
                    }}
                    disabled={step.status === "completed"}
                  >
                    {step.status === "completed" ? (
                      <>
                        <CheckIcon size={14} className="mr-1.5" />
                        Done
                      </>
                    ) : (
                      <>
                        <ArrowRightIcon size={14} className="mr-1.5" />
                        Start
                      </>
                    )}
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </section>

        <p className="mt-8 rounded-lg border border-border bg-surface/60 px-4 py-3 text-sm leading-relaxed text-muted">
          Each step carries a traceable rationale tied to your diagnostic results
          or observed performance. Completing a step updates your mastery and may
          adjust the path (for example, adding prerequisite revision after a
          difficult step).
        </p>
      </PageContainer>
    </Shell>
  );
}
