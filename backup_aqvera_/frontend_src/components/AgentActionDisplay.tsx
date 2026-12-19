// AI Agent Action Display Component
// Shows action execution state and results in the chat

import * as React from "react";
import {
  SparkIcon,
  CheckCircleIcon,
  AlertIcon,
  ChevronRightIcon,
  ArrowRightIcon,
} from "@/components/Icons";
import { Button } from "@/components/Button";

export interface AgentActionDisplayProps {
  action: string;
  status: "executing" | "completed" | "failed" | "needs_confirmation";
  description?: string;
  resultData?: Record<string, unknown> | unknown[];
  error?: string;
  onConfirm?: () => void;
  onCancel?: () => void;
  navigationUrl?: string;
}

export function AgentActionDisplay({
  action,
  status,
  description,
  resultData,
  error,
  onConfirm,
  onCancel,
  navigationUrl,
}: AgentActionDisplayProps) {
  const actionLabels: Record<string, string> = {
    search_courses: "Searching courses",
    open_course: "Opening course",
    open_lesson: "Opening lesson",
    resume_learning: "Resuming learning",
    open_dashboard: "Opening dashboard",
    get_learning_progress: "Opening progress",
    open_assessments: "Opening assessments",
    search_academic_tools: "Searching tools",
    open_academic_tool: "Opening tool",
    create_study_plan: "Creating study plan",
    create_flashcards: "Creating flashcards",
    create_quiz: "Creating quiz",
    save_bookmark: "Saving bookmark",
    open_user_notes: "Opening notes",
    open_settings: "Opening settings",
    open_course_library: "Opening course library",
    open_sections: "Opening sections",
    continue_last_course: "Continuing last course",
  };

  const label = actionLabels[action] || action;

  if (status === "executing") {
    return (
      <div className="flex gap-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-baby-blue/50 text-baby-blue-text">
          <SparkIcon size={16} className="animate-spin motion-reduce:animate-none" />
        </div>
        <div className="rounded-xl rounded-tl-none border border-border bg-surface px-4 py-3">
          <div className="flex items-center gap-2 text-xs text-muted">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-orange-fill motion-reduce:animate-none" />
            {description || label}…
          </div>
        </div>
      </div>
    );
  }

  if (status === "needs_confirmation") {
    return (
      <div className="flex gap-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-orange-light/50 text-orange-deep">
          <AlertIcon size={16} />
        </div>
        <div className="rounded-xl rounded-tl-none border border-orange/40 bg-orange-light/20 px-4 py-3">
          <div className="flex items-center gap-2 text-sm text-ink">
            <AlertIcon size={15} className="shrink-0" />
            <span className="font-medium">{description || `Confirm ${label}?`}</span>
          </div>
          <div className="mt-3 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
            <Button variant="secondary" size="sm" onClick={onCancel}>
              Cancel
            </Button>
            <Button variant="danger" size="sm" onClick={onConfirm}>
              Confirm
            </Button>
          </div>
        </div>
      </div>
    );
  }

  if (status === "failed") {
    return (
      <div className="flex gap-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-orange-light/50 text-orange-deep">
          <AlertIcon size={16} />
        </div>
        <div className="rounded-xl rounded-tl-none border border-orange-deep/40 bg-orange-light/20 px-4 py-3">
          <div className="flex items-start gap-2 text-sm text-ink">
            <AlertIcon size={15} className="mt-0.5 shrink-0" />
            <div>
              <p className="font-medium">{label} failed</p>
              {error && <p className="mt-0.5 text-xs text-muted">{error}</p>}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Completed
  return (
    <div className="flex gap-3">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-success-light/50 text-success">
        <CheckCircleIcon size={16} />
      </div>
      <div className="rounded-xl rounded-tl-none border border-success/40 bg-success-light/20 px-4 py-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sm text-ink">
            <CheckCircleIcon size={15} className="shrink-0" />
            <span className="font-medium">{label} completed</span>
          </div>
          {navigationUrl && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => window.location.href = navigationUrl}
              className="gap-1.5"
            >
              <ArrowRightIcon size={12} />
              View
            </Button>
          )}
        </div>
            {resultData && (
              <details className="mt-2 group">
                <summary className="flex items-center gap-1.5 cursor-pointer text-xs text-muted hover:text-ink">
                  <span>Details</span>
                  <ChevronRightIcon size={10} className="transition-transform group-open:rotate-90" />
                </summary>
                <pre className="mt-2 rounded-md bg-surface p-3 text-xs text-ink overflow-auto max-h-40">
                  {JSON.stringify(resultData, null, 2)}
                </pre>
              </details>
            )}
      </div>
    </div>
  );
}