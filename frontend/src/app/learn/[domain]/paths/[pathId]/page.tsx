"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { ArrowLeftIcon, ArrowRightIcon, GraduationIcon, BookIcon, ClockIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import { EduDomainHeader } from "@/components/EduDomainHeader";
import { EduDomainNavigation } from "@/components/EduDomainNavigation";
import { EduLearningProgress } from "@/components/EduLearningProgress";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";
import type { DomainDetail } from "@/lib/api";
import type { LearningPathResponse, PathStepResponse } from "@/lib/api";

export default function LearningPathDetailsPage() {
  const { key, pathId } = useParams() as { key: string; pathId: string };
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();
  const [domain, setDomain] = useState<DomainDetail | null>(null);
  const [path, setPath] = useState<LearningPathResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadPath = useCallback(async () => {
    if (!isAuthenticated || !key || !pathId) return;
    try {
      const [domRes, pathRes] = await Promise.all([
        api.getDomain(key),
        api.getLearningPath(Number(pathId)),
      ]);
      setDomain(domRes);
      setPath(pathRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load learning path.");
    } finally {
      setLoading(false);
    }
  }, [api, key, pathId, isAuthenticated]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      setLoading(true);
      await loadPath();
      if (!cancelled) setLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, [isAuthenticated, key, pathId, loadPath]);

  const completedSteps = path?.steps.filter((s) => s.status === "completed").length ?? 0;
  const totalSteps = path?.steps.length ?? 0;
  const progress = totalSteps > 0 ? (completedSteps / totalSteps) * 100 : 0;

  const openStep = (step: PathStepResponse) => {
    void router.push(`/learn/${key}/workspace`);
  };

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="space-y-5">
            <div className="h-5 w-1/3 rounded-md bg-surface-secondary animate-pulse" />
            <div className="h-4 w-1/2 rounded-md bg-surface-secondary animate-pulse" />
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
            <GraduationIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to view your learning path</h2>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <LinkButton href="/register">Create account</LinkButton>
              <LinkButton variant="secondary" href="/login">Sign in</LinkButton>
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (error || !path || !domain) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Learning path" title="Path not found" />
          <Alert tone="error" title="Unable to load path" className="mb-6">
            {error || "This learning path is not available."}
          </Alert>
          <div className="mt-6">
            <LinkButton href={`/learn/${key}/paths`} variant="secondary">
              Back to learning paths
            </LinkButton>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="7xl">
        <EduDomainHeader domain={domain} status="ready" />

        <EduDomainNavigation
          domainKey={key}
          domainLabel={domain.label}
          active="paths"
        />

        {/* Path header */}
        <section className="mb-10 rounded-xl border border-border bg-white p-6">
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div className="min-w-0">
              <div className="flex items-center gap-2 mb-2">
                <GraduationIcon size={20} className="text-blue-deep" />
                <span className="text-xs font-semibold uppercase tracking-[0.12em] text-blue-deep">
                  Learning path
                </span>
              </div>
              <h1 className="font-editorial text-2xl font-semibold text-ink leading-tight">
                {path.title}
              </h1>
              {path.description && (
                <p className="mt-2 text-sm leading-relaxed text-muted">
                  {path.description}
                </p>
              )}
            </div>
            <div className="flex items-center gap-3">
              <EduLearningProgress value={progress} label="Path progress" className="w-48" />
              <Badge
                tone="neutral"
                className={cn(
                  "hidden sm:block px-2.5 py-0.5",
                  path.starting_level === "beginner" ? "bg-success-light text-success border border-success/40" :
                  path.starting_level === "intermediate" ? "bg-baby-blue text-baby-blue-text border border-baby-blue/40" :
                  "bg-orange-light text-orange-deep border border-orange/40",
                )}
              >
                {path.starting_level.charAt(0).toUpperCase() + path.starting_level.slice(1)}
              </Badge>
            </div>
          </div>

          <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-lg border border-border bg-white p-4">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Assessed level</p>
              <p className="mt-1 font-editorial text-lg font-semibold text-ink">{path.starting_level.charAt(0).toUpperCase() + path.starting_level.slice(1)}</p>
            </div>
            <div className="rounded-lg border border-border bg-white p-4">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Total steps</p>
              <p className="mt-1 font-editorial text-lg font-semibold text-ink">{totalSteps}</p>
            </div>
            <div className="rounded-lg border border-border bg-white p-4">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Completed</p>
              <p className="mt-1 font-editorial text-lg font-semibold text-ink">{completedSteps}</p>
            </div>
            <div className="rounded-lg border border-border bg-white p-4">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Prerequisite gaps</p>
              <p className="mt-1 text-sm text-muted">{path.prerequisite_gaps.length} gap{path.prerequisite_gaps.length === 1 ? "" : "s"}</p>
            </div>
          </div>
        </section>

        {/* Steps */}
        <section className="mb-10">
          <h2 className="font-editorial text-xl font-semibold text-ink mb-5">
            Learning steps
          </h2>

          {path.steps.length === 0 ? (
            <EmptyState
              icon={<BookIcon size={22} />}
              title="No steps in this path"
              description="The learning path has no steps yet. Generate a new path to get started."
              action={
                <LinkButton href={`/learn/${key}/paths`} variant="secondary">
                  Back to learning paths
                </LinkButton>
              }
            />
          ) : (
            <div className="space-y-3">
              {path.steps.map((step, index) => {
                const isCompleted = step.status === "completed";
                return (
                  <div
                    key={step.step_id}
                    className={cn(
                      "group rounded-xl border p-4 transition-colors",
                      isCompleted
                        ? "border-success bg-success-light/30"
                        : "border-border bg-white hover:border-blue/50 hover:shadow-sm",
                    )}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-[10px] font-bold tracking-tighter">
                            {index + 1}
                          </span>
                          <h3 className="font-medium text-ink leading-snug group-hover:text-blue-deep">
                            {step.concept_label ?? "Untitled step"}
                          </h3>
                          <span
                            className={cn(
                              "inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium",
                              isCompleted
                                ? "bg-success text-success-text border border-success/40"
                                : "bg-surface text-muted border border-border",
                            )}
                          >
                            {isCompleted ? "Completed" : step.step_type.charAt(0).toUpperCase() + step.step_type.slice(1)}
                          </span>
                        </div>
                        {step.rationale && (
                          <p className="text-sm text-muted line-clamp-2">{step.rationale}</p>
                        )}
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => void openStep(step)}
                          className="whitespace-nowrap"
                        >
                          Open
                          <ArrowRightIcon size={12} className="ml-1" />
                        </Button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        {path.prerequisite_gaps.length > 0 && (
          <section className="mb-10 rounded-xl border border-border bg-orange-light/50 p-6">
            <h3 className="text-xs font-semibold uppercase tracking-[0.12em] text-orange-deep mb-3">
              Prerequisite gaps
            </h3>
            <p className="text-sm text-muted">
              Complete these prerequisites before starting this path:{" "}
              {path.prerequisite_gaps.join(", ")}.
            </p>
          </section>
        )}
      </PageContainer>
    </Shell>
  );
}

