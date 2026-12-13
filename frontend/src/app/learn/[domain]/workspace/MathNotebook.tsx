"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { ListSkeleton } from "@/components/Skeleton";
import {
  PiIcon,
  ClipboardIcon,
  ArrowRightIcon,
} from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import { AiTutorPane } from "@/components/AiTutorPane";
import { MasteryBadge } from "@/components/MasteryBadge";
import type { PathStepResponse } from "@/lib/api";
import { MathGrid } from "@/components/MathGrid";
import { MathEquation } from "@/components/MathEquation";
import { MathLearningPaths } from "@/components/MathLearningPaths";
import { MathAdaptiveAssessment } from "@/components/MathAdaptiveAssessment";
import { MathFormulaLibrary } from "@/components/MathFormulaLibrary";

export default function MathNotebook() {
  const { key } = useParams() as { key: string };
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();

  const [path, setPath] = useState<{
    path_id: number;
    steps: PathStepResponse[];
    starting_level: string;
    domain_label: string;
  } | null>(null);
  const [stepIndex, setStepIndex] = useState(0);
  const [error, setError] = useState("");
  const [selectedPath, setSelectedPath] = useState<string | null>(null);

  const loadPath = useCallback(async () => {
    if (!key) return;
    try {
      const saved = sessionStorage.getItem(`aqvera_path_${key}`);
      let pathId: number | null = null;
      if (saved) {
        try { pathId = JSON.parse(saved) as number; } catch { pathId = null; }
      }
      if (!pathId) {
        setError("No learning path found. Generate a path first.");
        return;
      }
      const p = await api.getLearningPath(pathId);
      setPath({
        path_id: p.path_id,
        steps: p.steps,
        starting_level: p.starting_level,
        domain_label: p.domain_label,
      });
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load your learning path.",
      );
    }
  }, [api, key]);

  useEffect(() => {
    if (!isAuthenticated) return;
    const timer = setTimeout(() => {
      void loadPath();
    }, 0);
    return () => clearTimeout(timer);
  }, [isAuthenticated, key, loadPath]);

  const step = path?.steps[stepIndex];

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="space-y-5">
            <ListSkeleton count={3} />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Math Notebook" title="Sign in to continue" />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <PiIcon size={36} className="mb-4 text-math-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to open the Mathematics workspace</h2>
            <p className="mt-2 text-sm text-muted">
              Access learning paths, adaptive assessments, formula library, and
              AI-guided mathematics tutoring.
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

  if (error || !path) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Math Notebook" title="Learning workspace" />
          <Alert tone="error" title="Workspace unavailable" className="mb-6">
            {error || "No learning path found."}
          </Alert>
          <div className="mt-6 flex flex-wrap gap-3">
            <Button variant="primary" onClick={() => router.push(`/learn/${key}/path`)}>
              <ArrowRightIcon size={16} className="mr-2" />
              Generate learning path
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
        {/* Math notebook header */}
        <PageHeader
          eyebrow="Math Notebook · Mathematics"
          title={step?.concept_label ?? "Current lesson"}
          description={
            step?.rationale
              ? `Step ${stepIndex + 1} of ${path.steps.length} — {step.rationale}`
              : `Step ${stepIndex + 1} of ${path.steps.length}`
          }
          actions={
            <div className="flex items-center gap-2">
              <MasteryBadge state="learning" mastery={0.5} />
              <Button variant="ghost" size="sm" onClick={() => router.push(`/learn/${key}/path`)}>
                Full path
              </Button>
            </div>
          }
        />

        {error && <Alert tone="error" title="Unable to load lesson" className="mb-6">{error}</Alert>}

        {/* Math notebook hero strip */}
        <section className="mb-6 flex flex-col lg:flex-row gap-6 items-start">
          <div className="flex-1 min-w-0">
            <MathGrid className="mb-4" />
          </div>
          <div className="flex-1 min-w-0 lg:w-80">
            <MathEquation
              label="Example"
              equation="f'(x) = lim_{h → 0} (f(x+h) - f(x)) / h"
              description="Derivative definition · illustrative notation panel"
            />
            <div className="rounded-xl border border-border bg-math-light p-4 mt-4">
              <h3 className="font-medium text-ink mb-1">Math Notebook</h3>
              <p className="text-sm text-muted">
                Organize your mathematics studies by learning path, complete
                required adaptive assessments, and access formulas and tools.
              </p>
            </div>
          </div>
        </section>

        <div className="grid lg:grid-cols-12 gap-6">
          {/* Left: Lesson context + content */}
          <div className="lg:col-span-8 space-y-6">
            {/* Current context */}
            <section className="rounded-xl border border-border bg-white p-5">
              <div className="flex items-center justify-between gap-3 mb-3">
                <div className="flex items-center gap-2">
                  <PiIcon size={18} className="text-math-deep" />
                  <span className="text-xs font-semibold uppercase tracking-[0.12em] text-math-deep">Current topic</span>
                </div>
                <MasteryBadge state="learning" mastery={0.5} />
              </div>
              <h2 className="font-editorial text-xl font-semibold text-ink">
                {step?.concept_label ?? "Untitled step"}
              </h2>
              <p className="mt-1 text-sm text-muted">
                {step?.step_type?.charAt(0).toUpperCase() + (step?.step_type ?? "").slice(1)} ·
                {stepIndex + 1} of {path.steps.length}
              </p>
              {step?.rationale && (
                <p className="mt-3 text-sm text-muted leading-relaxed">
                  Why this step: {step.rationale}
                </p>
              )}
            </section>

            {/* Lesson content */}
            <section className="rounded-xl border border-border bg-white p-5">
              <h3 className="font-editorial text-md font-semibold text-ink mb-3">Lesson</h3>
              <div className="prose prose-sm text-sm leading-relaxed text-ink max-w-none">
                <p>
                  This lesson covers <strong>{step?.concept_label ?? "the current concept"}</strong>. AQVERA&apos;s
                  AI tutor can explain it at your diagnosed level, provide examples, and walk through mathematical
                  problems step by step. Use the tutor panel to ask questions.
                </p>
                <p className="mt-4">
                  <strong>Key idea:</strong> Complete the required adaptive assessments before advancing to the
                  next step in your selected learning path.
                </p>
                <div className="mt-6 rounded-lg border border-border bg-surface-secondary p-4">
                  <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted mb-2">Mathematical notation</p>
                  <p className="text-sm font-mono text-ink">∫ₐᵇ f(x) dx</p>
                  <p className="text-sm font-mono text-ink">a² + b² = c²</p>
                  <p className="text-sm font-mono text-ink">e^(iπ) + 1 = 0</p>
                </div>
              </div>
            </section>

            {/* Navigation */}
            <section className="rounded-xl border border-border bg-white p-5">
              <div className="flex items-center justify-between gap-4">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setStepIndex((i) => Math.max(i - 1, 0))}
                  disabled={stepIndex === 0}
                  className="whitespace-nowrap"
                >
                  <ArrowRightIcon size={14} className="-mr-1 rotate-180" />
                  Previous
                </Button>
                <span className="text-xs text-muted">Step {stepIndex + 1} of {path.steps.length}</span>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() =>
                    setStepIndex((i) => (i >= path.steps.length - 1 ? i : i + 1))
                  }
                  className="whitespace-nowrap"
                >
                  Next
                  <ArrowRightIcon size={14} className="ml-1" />
                </Button>
              </div>
            </section>
          </div>

          {/* Right: AI tutor + math panels */}
          <div className="lg:col-span-4 space-y-6 flex flex-col">
            <AiTutorPane
              domainKey={key}
              domainLabel={path.domain_label}
              topic={step?.concept_label ?? undefined}
              courseId={undefined}
              lessonId={undefined}
            />

            {/* Math learning paths */}
            <section className="rounded-xl border border-border bg-white p-4 flex-1 min-h-0 flex flex-col shadow-sm">
              <div className="flex items-center justify-between gap-3 border-b border-border bg-surface-secondary px-3 py-2.5 mb-3">
                <PiIcon size={14} className="text-math-deep" />
                <span className="text-xs font-semibold uppercase tracking-[0.12em] text-math-deep">
                  Choose learning path
                </span>
              </div>
              <MathLearningPaths
                onSelectPath={(id) => setSelectedPath(id)}
                selectedPath={selectedPath}
                className="flex-1 min-h-0 overflow-y-auto"
              />
            </section>

            {/* Adaptive assessment flow */}
            <section className="rounded-xl border border-border bg-white p-4 flex-1 min-h-0 flex flex-col shadow-sm">
              <div className="flex items-center justify-between gap-3 border-b border-border bg-surface-secondary px-3 py-2.5 mb-3">
                <ClipboardIcon size={14} className="text-math-deep" />
                <span className="text-xs font-semibold uppercase tracking-[0.12em] text-math-deep">
                  Required assessment
                </span>
              </div>
              <MathAdaptiveAssessment
                pathId={selectedPath}
                className="flex-1 min-h-0 overflow-y-auto"
              />
            </section>

            {/* Formula library */}
            <MathFormulaLibrary className="flex-1 min-h-0" />
          </div>
        </div>
      </PageContainer>
    </Shell>
  );
}
