"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { Field } from "@/components/Field";
import { SparkIcon, LoaderIcon, CheckIcon, ArrowRightIcon, CompassIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { DiagnosticNextResponse } from "@/lib/api";
import { cn } from "@/lib/cn";

const STORAGE_KEY_PREFIX = "aqvera_diagnostic_";

function sessionKey(domainKey: string) {
  return `${STORAGE_KEY_PREFIX}${domainKey}`;
}

interface DiagnosticState {
  session_id: number;
  question: DiagnosticNextResponse["question"];
}

export default function DiagnosticPage() {
  const { key } = useParams() as { key: string };
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();

  const [sessionId, setSessionId] = useState<number | null>(null);
  const [question, setQuestion] = useState<DiagnosticNextResponse["question"] | null>(null);
  const [status, setStatus] = useState<string>("");
  const [completed, setCompleted] = useState(false);
  const [result, setResult] = useState<DiagnosticNextResponse["result"] | null>(null);
  const [message, setMessage] = useState("");
  const [answering, setAnswering] = useState(false);
  const [error, setError] = useState("");
  const [answerText, setAnswerText] = useState("");
  const [selectedOption, setSelectedOption] = useState<string | null>(null);

  const startedRef = useRef(false);

  const loadInProgress = useCallback(() => {
    if (!key) return;
    try {
      const raw = sessionStorage.getItem(sessionKey(key));
      if (raw) {
        const parsed = JSON.parse(raw) as DiagnosticState;
        setSessionId(parsed.session_id);
        setQuestion(parsed.question);
        setStatus("in_progress");
      }
    } catch {
      // ignore corrupt storage
    }
  }, [key]);

  const persist = useCallback((next: DiagnosticNextResponse) => {
    if (!key || !next.session_id) return;
    sessionStorage.setItem(
      sessionKey(key),
      JSON.stringify({ session_id: next.session_id, question: next.question }),
    );
  }, [key]);

  useEffect(() => {
    if (!isAuthenticated || startedRef.current) return;
    startedRef.current = true;
    loadInProgress();
  }, [isAuthenticated, key, loadInProgress]);

  const startDiagnostic = useCallback(async () => {
    setError("");
    setAnswering(true);
    try {
      const next = await api.startDiagnostic({
        domain_key: key,
        educational_background: "",
        self_assessment: "",
      });
      persist(next);
      setSessionId(next.session_id);
      setQuestion(next.question);
      setStatus(next.status);
      setCompleted(next.completed);
      setResult(next.result);
      setMessage(next.message);
      if (next.completed) {
        sessionStorage.removeItem(sessionKey(key));
        if (next.session_id) {
          router.push(`/learn/${key}/diagnostic/${next.session_id}/result`);
        }
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not start the diagnostic.",
      );
    } finally {
      setAnswering(false);
    }
  }, [api, key, persist, router]);

  const submitAnswer = useCallback(async () => {
    if (!sessionId) return;
    const text = answerText.trim() || selectedOption;
    if (!text) return;
    setError("");
    setAnswering(true);
    try {
      const next = await api.submitDiagnosticAnswer(sessionId, {
        session_id: sessionId,
        answer_text: answerText || undefined,
        selected_option: selectedOption || undefined,
      });
      persist(next);
      setQuestion(next.question);
      setStatus(next.status);
      setCompleted(next.completed);
      setResult(next.result);
      setMessage(next.message);
      setAnswerText("");
      setSelectedOption(null);
      if (next.completed) {
        sessionStorage.removeItem(sessionKey(key));
        if (next.session_id) {
          router.push(`/learn/${key}/diagnostic/${next.session_id}/result`);
        }
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not submit your answer.",
      );
    } finally {
      setAnswering(false);
    }
  }, [api, sessionId, answerText, selectedOption, key, persist, router]);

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
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to assess your level</h2>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <LinkButton href="/register">Create account</LinkButton>
              <LinkButton variant="secondary" href="/login">Sign in</LinkButton>
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  // Completed → show results (even on the diagnostic page URL).
  if (completed && result) {
    sessionStorage.removeItem(sessionKey(key));
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader
            eyebrow="Diagnostic"
            title="Your assessed level"
            description="Here is what AQVERA diagnosed about your knowledge."
          />
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div className="rounded-xl border border-border bg-white p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Assessed level</p>
              <p className="mt-2 font-editorial text-2xl font-semibold text-ink">{result.level}</p>
              <p className="mt-1 text-xs text-muted">
                Confidence: {Math.round(result.confidence * 100)}%
              </p>
            </div>
            <div className="rounded-xl border border-border bg-white p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Concepts assessed</p>
              <p className="mt-2 font-editorial text-2xl font-semibold text-ink">{result.assessed_count}</p>
            </div>
            <div className="rounded-xl border border-border bg-white p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Strengths</p>
              <p className="mt-1 text-sm text-muted leading-relaxed">
                {result.strengths.join(", ") || "—"}
              </p>
            </div>
          </div>

          {result.missing_prerequisites.length > 0 && (
            <section className="mt-8 rounded-xl border border-border bg-orange-light/50 p-5">
              <h3 className="font-editorial text-md font-semibold text-ink mb-2">Missing prerequisites</h3>
              <p className="text-sm text-muted mb-3">
                AQVERA detected gaps you should fill before advancing:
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
            <Button variant="primary" onClick={() => router.push(`/learn/${key}/path`)}>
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

  if (error) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Diagnostic" title="Assess your level" />
          <Alert tone="error" title="Diagnostic unavailable" className="mb-6">
            {error}
          </Alert>
          <div className="mt-6">
            <Button variant="primary" onClick={startDiagnostic}>
              <SparkIcon size={16} className="mr-2" />
              Try again
            </Button>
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
          title="Discover your level"
          description="Answer a few adaptive questions so AQVERA can find the right starting point for you. This is not a graded exam."
        />

        {!sessionId && !question ? (
          <div className="rounded-xl border border-border bg-white p-10 text-center">
            <CompassIcon size={40} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink mb-3">Ready to assess {key}?</h2>
            <p className="mb-6 text-sm text-muted max-w-sm mx-auto">
              AQVERA will ask adaptive questions based on what you already know.
              Questions get easier or harder depending on your answers.
            </p>
            <Button
              variant="primary"
              onClick={startDiagnostic}
              disabled={answering}
              className="w-full md:w-auto"
            >
              {answering ? (
                <>
                  <LoaderIcon size={18} className="animate-spin mr-2 motion-reduce:animate-none" />
                  Starting…
                </>
              ) : (
                <>
                  <SparkIcon size={16} className="mr-2" />
                  Start diagnostic
                </>
              )}
            </Button>
          </div>
        ) : (
          <>
            {message && (
              <p className="mb-4 text-sm text-muted">{message}</p>
            )}
            <form onSubmit={(e) => { e.preventDefault(); void submitAnswer(); }} className="space-y-4">
              <div className="rounded-xl border border-border bg-white p-6">
                <p className="text-sm font-medium text-ink">{question?.question_text ?? "Loading question…"}</p>
                {question?.concept_label && (
                  <p className="mt-1 text-xs text-muted">
                    Concept: {question.concept_label} · {question.difficulty}
                  </p>
                )}
                {question?.options && question.options.length > 0 ? (
                  <div className="mt-4 space-y-2">
                    {question.options.map((opt) => (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => setSelectedOption(opt)}
                        disabled={answering}
                        className={cn(
                          "w-full text-left rounded-lg border px-4 py-3 text-sm transition-colors",
                          selectedOption === opt
                            ? "border-blue bg-blue-light text-blue-deep"
                            : "border-border text-ink hover:bg-surface-secondary",
                        )}
                      >
                        {opt}
                      </button>
                    ))}
                  </div>
                ) : (
                  <Field
                    id="diagnostic-answer"
                    label="Your answer"
                    hint="Explain in your own words."
                  >
                    {({ id, ...inputProps }) => (
                      <textarea
                        id={id}
                        {...inputProps}
                        value={answerText}
                        onChange={(e) => setAnswerText(e.target.value)}
                        rows={4}
                        placeholder="Type your answer here…"
                        disabled={answering}
                        className="mt-2"
                      />
                    )}
                  </Field>
                )}
              </div>

              <div className="flex justify-end">
                <Button
                  type="submit"
                  variant="primary"
                  disabled={answering || (!question?.options && !answerText.trim() && !selectedOption)}
                  className="whitespace-nowrap"
                >
                  {answering ? (
                    <>
                      <LoaderIcon size={16} className="animate-spin mr-2 motion-reduce:animate-none" />
                      Submitting…
                    </>
                  ) : (
                    <>
                      <CheckIcon size={16} className="mr-2" />
                      Submit answer
                    </>
                  )}
                </Button>
              </div>
            </form>
          </>
        )}
      </PageContainer>
    </Shell>
  );
}
