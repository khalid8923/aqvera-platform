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
  ArrowRightIcon,
  CompassIcon,
  LayoutIcon,
  TerminalIcon,
  CodeIcon,
  GitBranchIcon,
  SparkIcon,
} from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import { AiTutorPane } from "@/components/AiTutorPane";
import { MasteryBadge } from "@/components/MasteryBadge";
import type { PathStepResponse } from "@/lib/api";
import { CodeEditor } from "@/components/CodeEditor";
import { Terminal } from "@/components/Terminal";
import { DevToolLibrary } from "@/components/DevToolLibrary";
import { ChatActionBar } from "@/components/ChatActionBar";
import { ProgrammingLearningPaths } from "@/components/ProgrammingLearningPaths";

export default function DeveloperStudio() {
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
  const [stepIndex] = useState(0);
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
          <PageHeader
            eyebrow="Developer Studio"
            title="Sign in to continue"
          />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-slate-muted" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to open the Programming workspace</h2>
            <p className="mt-2 text-sm text-muted">
              Build software projects, write code, and learn with AQVERA&apos;s
              AI-guided developer tools.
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
          <PageHeader eyebrow="Developer Studio" title="Learning workspace" />
          {key === "programming" ? (
            <ProgrammingLearningPaths />
          ) : (
            <>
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
            </>
          )}
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow="Developer Studio · Programming"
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

        {/* IDE Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 h-[70vh]">
          {/* Left: Project explorer */}
          <div className="lg:col-span-3 space-y-4 min-h-0 flex flex-col">
            <section className="rounded-xl border border-slate-border bg-white flex-1 flex-col shadow-sm">
              <div className="flex items-center justify-between gap-3 border-b border-slate-border bg-slate-light px-4 py-3">
                <div className="flex items-center gap-2">
                  <LayoutIcon size={16} className="text-slate-deep" />
                  <span className="text-xs font-semibold uppercase tracking-[0.12em] text-slate-deep">Project</span>
                </div>
                <Button variant="ghost" size="icon" onClick={() => {}} className="h-8 w-8 shrink-0 text-slate-muted hover:bg-surface-secondary">
                  <GitBranchIcon size={14} />
                </Button>
              </div>
              <div className="flex-1 min-h-0 overflow-y-auto p-3 space-y-1">
                <div className="flex items-center gap-2 p-1.5 rounded-lg text-sm text-slate-muted hover:bg-surface-secondary cursor-pointer">
                  <CodeIcon size={14} className="shrink-0 text-muted" />
                  <span className="truncate">src/components</span>
                </div>
                <div className="flex items-center gap-2 p-1.5 rounded-lg text-sm text-slate-muted hover:bg-surface-secondary cursor-pointer">
                  <CodeIcon size={14} className="shrink-0 text-muted" />
                  <span className="truncate">src/pages</span>
                </div>
                <div className="flex items-center gap-2 p-1.5 rounded-lg text-sm text-slate-muted hover:bg-surface-secondary cursor-pointer">
                  <CodeIcon size={14} className="shrink-0 text-muted" />
                  <span className="truncate">package.json</span>
                </div>
                <div className="flex items-center gap-2 p-1.5 rounded-lg text-sm text-slate-muted hover:bg-surface-secondary cursor-pointer">
                  <CodeIcon size={14} className="shrink-0 text-muted" />
                  <span className="truncate">tsconfig.json</span>
                </div>
                <div className="flex items-center gap-2 p-1.5 rounded-lg text-sm text-slate-muted hover:bg-surface-secondary cursor-pointer">
                  <CodeIcon size={14} className="shrink-0 text-muted" />
                  <span className="truncate">README.md</span>
                </div>
              </div>
              <div className="border-t border-slate-border px-4 py-3">
                <Button variant="ghost" size="sm" onClick={() => {}} className="w-full text-left text-xs text-slate-deep hover:bg-surface-secondary">
                  <SparkIcon size={12} className="mr-1.5" />
                  New file
                </Button>
              </div>
            </section>
          </div>

          {/* Center: Editor + Terminal */}
          <div className="lg:col-span-6 space-y-4 flex flex-col min-h-0">
            <section className="flex-1 min-h-0 flex flex-col rounded-xl border border-slate-border bg-white shadow-sm">
              <div className="flex items-center justify-between gap-3 border-b border-slate-border bg-slate-light px-4 py-3">
                <div className="flex items-center gap-2">
                  <TerminalIcon size={16} className="text-slate-deep" />
                  <span className="text-xs font-semibold uppercase tracking-[0.12em] text-slate-deep">Editor</span>
                </div>
                <Button variant="ghost" size="icon" onClick={() => {}} className="h-8 w-8 shrink-0 text-slate-muted hover:bg-surface-secondary">
                  <CodeIcon size={14} />
                </Button>
              </div>
              <div className="flex-1 min-h-0">
                <CodeEditor />
              </div>
            </section>

            <section className="h-48 rounded-xl border border-slate-border bg-white shadow-sm">
              <div className="flex items-center justify-between gap-3 border-b border-slate-border bg-slate-light px-4 py-3">
                <div className="flex items-center gap-2">
                  <TerminalIcon size={16} className="text-slate-deep" />
                  <span className="text-xs font-semibold uppercase tracking-[0.12em] text-slate-deep">Terminal</span>
                </div>
              </div>
              <div className="h-full">
                <Terminal />
              </div>
            </section>
          </div>

          {/* Right: AI tutor + tools */}
          <div className="lg:col-span-3 space-y-4 flex flex-col min-h-0">
            <AiTutorPane
              domainKey={key}
              domainLabel={path.domain_label}
              topic={step?.concept_label ?? undefined}
              courseId={undefined}
              lessonId={undefined}
            />

            <section className="rounded-xl border border-slate-border bg-white p-4 flex-1 min-h-0 flex flex-col shadow-sm">
              <div className="flex items-center justify-between gap-3 border-b border-slate-border bg-slate-light px-3 py-2.5 mb-3">
                <span className="text-xs font-semibold uppercase tracking-[0.12em] text-slate-deep">Chat actions</span>
              </div>
              <ChatActionBar className="flex-1 min-h-0" />
            </section>

            <DevToolLibrary className="flex-1 min-h-0" />
          </div>
        </div>

        {/* Lesson context bar (below IDE) */}
        <div className="mt-6 grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-12">
            <section className="rounded-xl border border-border bg-white p-5">
              <div className="flex items-center justify-between gap-3 mb-3">
                <div className="flex items-center gap-2">
                  <CodeIcon size={18} className="text-slate-deep" />
                  <span className="text-xs font-semibold uppercase tracking-[0.12em] text-slate-deep">Current topic</span>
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
          </div>
        </div>
      </PageContainer>
    </Shell>
  );
}
