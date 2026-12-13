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
  BookIcon,
  CardsIcon,
  ClipboardIcon,
  ChartIcon,
  ArrowRightIcon,
  CompassIcon,
  DnaIcon,
} from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import { AiTutorPane } from "@/components/AiTutorPane";
import { MasteryBadge } from "@/components/MasteryBadge";
import type { PathStepResponse } from "@/lib/api";
import { Math as MathExpr } from "@/components/Math";
import { BioToolLibrary } from "@/components/BioToolLibrary";
import { BioCellVisual } from "@/components/BioCellVisual";
import { BioDNAMotif } from "@/components/BioDNAMotif";
import { ChatActionBar } from "@/components/ChatActionBar";

export default function BioDiscoveryStudio() {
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
  const isLast = path ? stepIndex >= path.steps.length - 1 : false;

  const nextStep = () => {
    if (path && !isLast) setStepIndex((i) => i + 1);
  };
  const prevStep = () => {
    setStepIndex((i) => Math.max(i - 1, 0));
  };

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
          <PageHeader eyebrow="Bio Discovery Studio" title="Sign in to continue" />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to open the Biology workspace</h2>
            <p className="mt-2 text-sm text-muted">
              Explore cell biology, genetics, ecology, and physiology with
              AQVERA&apos;s AI-guided tools and tutor.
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
          <PageHeader eyebrow="Bio Discovery Studio" title="Learning workspace" />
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
        {/* Bio Discovery Studio header */}
        <PageHeader
          eyebrow="Bio Discovery Studio · Biology"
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

        {/* Biology hero visual strip */}
        <section className="mb-8 flex flex-col lg:flex-row gap-6 items-start">
          <div className="flex-1 min-w-0">
            <BioCellVisual className="mb-4" />
          </div>
          <div className="flex-1 min-w-0 lg:w-80">
            <BioDNAMotif className="mb-4" />
            <div className="rounded-xl border border-border bg-green-light p-4">
              <h3 className="font-medium text-ink mb-1">Explore biology</h3>
              <p className="text-sm text-muted">
                Study cell structure, genetics, ecology, and physiology with
                deterministic tools and an AI tutor that knows your diagnosed level.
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
                  <DnaIcon size={18} className="text-green-deep" />
                  <span className="text-xs font-semibold uppercase tracking-[0.12em] text-green-deep">Current topic</span>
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
                  AI tutor can explain it at your diagnosed level, provide examples, and walk through problems
                  step by step. Use the tutor panel on the right to ask questions.
                </p>
                <p className="mt-4">
                  <strong>Key idea:</strong> Work through the explanation, then try a practice question before
                  marking the step complete.
                </p>
                <div className="mt-6 rounded-lg border border-border bg-surface-secondary p-4">
                  <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted mb-2">Mathematical notation</p>
                  <p className="text-sm font-mono text-ink">F = ma</p>
                  <p className="text-sm font-mono text-ink">E = mc<MathExpr expression="2" inline className="ml-0.5" /></p>
                  <p className="text-sm font-mono text-ink">∫ f(x) dx</p>
                </div>
              </div>
            </section>

            {/* Navigation */}
            <section className="rounded-xl border border-border bg-white p-5">
              <div className="flex items-center justify-between gap-4">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={prevStep}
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
                  onClick={nextStep}
                  disabled={isLast}
                  className="whitespace-nowrap"
                >
                  Next
                  <ArrowRightIcon size={14} className="ml-1" />
                </Button>
              </div>
            </section>
          </div>

          {/* Right: AI tutor + tools */}
          <div className="lg:col-span-4 space-y-6">
            <AiTutorPane
              domainKey={key}
              domainLabel={path.domain_label}
              topic={step?.concept_label ?? undefined}
              courseId={undefined}
              lessonId={undefined}
            />

            {/* Chat action bar - integrated with AiTutorPane */}
            <section className="rounded-xl border border-border bg-white p-5">
              <h3 className="font-editorial text-md font-semibold text-ink mb-3">Chat actions</h3>
              <p className="text-sm text-muted mb-4">
                Attach materials, record voice, or explore generation features during your tutoring session.
              </p>
              <ChatActionBar />
            </section>

            {/* Student tools */}
            <section className="rounded-xl border border-border bg-white p-5">
              <h3 className="font-editorial text-md font-semibold text-ink mb-4">Student tools</h3>
              <div className="space-y-3">
                <LinkButton
                  href="/notes"
                  variant="secondary"
                  size="sm"
                  className="w-full text-left justify-start"
                >
                  <BookIcon size={16} className="mr-2" />
                  Notes
                </LinkButton>
                <LinkButton
                  href="/flashcards"
                  variant="secondary"
                  size="sm"
                  className="w-full text-left justify-start"
                >
                  <CardsIcon size={16} className="mr-2" />
                  Flashcards
                </LinkButton>
                <LinkButton
                  href="/assessments"
                  variant="secondary"
                  size="sm"
                  className="w-full text-left justify-start"
                >
                  <ClipboardIcon size={16} className="mr-2" />
                  Assessments
                </LinkButton>
                <LinkButton
                  href="/progress"
                  variant="secondary"
                  size="sm"
                  className="w-full text-left justify-start"
                >
                  <ChartIcon size={16} className="mr-2" />
                  Progress
                </LinkButton>
              </div>
            </section>

            {/* Biology-specific tool library */}
            <BioToolLibrary />
          </div>
        </div>
      </PageContainer>
    </Shell>
  );
}
