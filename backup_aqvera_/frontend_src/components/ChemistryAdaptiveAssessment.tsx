"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ChevronRightIcon, CheckCircleIcon, ClockIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Alert } from "@/components/Alert";
import { cn } from "@/lib/cn";
import { useAuth } from "@/components/AuthContext";

interface AssessmentStage {
  id: string;
  label: string;
  description: string;
  required: boolean;
}

const STAGES: AssessmentStage[] = [
  {
    id: "foundation",
    label: "Foundation Assessment",
    description: "Tests essential chemistry, formulas, equations, mole concept, calculations, units, conversions, bonding, and fundamental reaction concepts.",
    required: true,
  },
  {
    id: "specialized",
    label: "Specialized Assessment",
    description: "Tests knowledge relevant to your selected chemistry learning path.",
    required: true,
  },
];

interface ChemistryAdaptiveAssessmentProps {
  pathId: string | null;
  className?: string;
}

export function ChemistryAdaptiveAssessment({
  pathId,
  className,
}: ChemistryAdaptiveAssessmentProps) {
  const { apiFetch, isAuthenticated } = useAuth();
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [completedStages, setCompletedStages] = useState<Set<string>>(new Set());
  const [error, setError] = useState("");

  const loadDiagnosticResults = useCallback(async () => {
    if (!isAuthenticated) return;
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch("/api/diagnostic/sessions");
      if (!res.ok) {
        setError("We could not load your diagnostic sessions.");
        return;
      }
      const data = (await res.json()) as Array<{ domain_key: string; completed: boolean }>;
      const completed = new Set<string>();
      data.forEach((s) => {
        if (s.completed) completed.add(s.domain_key);
      });
      setCompletedStages(completed);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load diagnostic sessions.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch, isAuthenticated]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      await loadDiagnosticResults();
      if (!cancelled) setLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, [isAuthenticated, loadDiagnosticResults]);

  const isStageCompleted = (stageId: string) => {
    return completedStages.has(stageId);
  };

  const bothCompleted = STAGES.every((s) => isStageCompleted(s.id));

  const handleStartStage = () => {
    if (!isAuthenticated) return;
    if (!pathId) return;
    // Navigate to the existing diagnostic page for chemistry
    void router.push(`/learn/chemistry/diagnostic`);
  };

  return (
    <section className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between gap-3 mb-3">
        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-chemistry-deep">
          Required adaptive assessment
        </span>
        <Badge
          tone={bothCompleted ? "neutral" : "outline"}
          className={cn(bothCompleted ? "bg-chemistry-fill text-white border-chemistry" : "")}
        >
          {STAGES.filter((s) => isStageCompleted(s.id)).length} of {STAGES.length} complete
        </Badge>
      </div>

      {!isAuthenticated && (
        <Alert tone="info" className="mb-4">
          Reconnect to your demo workspace to access the adaptive assessment for{" "}
          {pathId ?? "your selected path"}.
        </Alert>
      )}

      <div className="space-y-3">
        {STAGES.map((stage, index) => {
          const completed = isStageCompleted(stage.id);
          const previousCompleted =
            index === 0 || isStageCompleted(STAGES[index - 1].id);
          const disabled = !previousCompleted || !pathId;

          return (
            <div
              key={stage.id}
              className={cn(
                "relative flex items-center justify-between rounded-xl border p-4 transition-colors",
                completed
                  ? "border-chemistry bg-chemistry-light/30"
                  : disabled
                  ? "border-border/40 bg-surface-secondary/40"
                  : "border-chemistry-deep/60 hover:border-chemistry-deep hover:shadow-sm",
              )}
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-[10px] font-bold tracking-tighter">
                    {index + 1}
                  </span>
                  <h4 className="font-medium text-ink leading-snug">
                    {stage.label}
                  </h4>
                  {stage.required && (
                    <Badge tone="neutral">Required</Badge>
                  )}
                </div>
                <p className="text-[11px] text-muted leading-relaxed">
                  {stage.description}
                </p>

                {completed ? (
                  <div className="mt-3 flex items-center gap-2 text-xs text-success">
                    <CheckCircleIcon size={12} />
                    <span>Assessment completed</span>
                  </div>
                ) : (
                  <div className="mt-3 flex items-center gap-2 text-[11px] text-muted">
                    <ClockIcon size={12} />
                    <span>
                      {disabled
                        ? previousCompleted === false
                          ? "Complete the previous stage first"
                          : "Select a learning path first"
                        : "Ready to start"}
                    </span>
                  </div>
                )}
              </div>

              <div className="flex-shrink-0 ml-4">
                {completed ? (
                  <Badge tone="neutral">Complete</Badge>
                ) : disabled ? (
                  <Badge tone="outline">Locked</Badge>
                ) : (
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => void handleStartStage()}
                    className="whitespace-nowrap"
                  >
                    Start assessment
                    <ChevronRightIcon size={12} className="ml-1" />
                  </Button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {!bothCompleted && pathId && isAuthenticated && (
        <Alert
          tone="info"
          title="Learning path locked"
          className="mt-4 border-t border-border pt-4"
        >
          Both the Foundation Assessment and Specialized Assessment must be
          completed before you can enter the {pathId} learning path.
        </Alert>
      )}

      {error && <Alert tone="error">{error}</Alert>}

      {loading && (
        <div className="h-8 w-full animate-pulse rounded-md bg-surface-secondary" />
      )}
    </section>
  );
}
