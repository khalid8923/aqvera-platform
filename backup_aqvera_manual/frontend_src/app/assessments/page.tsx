"use client";

import { useCallback, useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Alert } from "@/components/Alert";
import { EmptyState } from "@/components/EmptyState";
import { ListSkeleton } from "@/components/Skeleton";
import { Dialog } from "@/components/Dialog";
import { Field, inputClasses } from "@/components/Field";
import { useAuth } from "@/components/AuthContext";
import { formatDate } from "@/lib/format";
import type { Assessment } from "@/lib/types";
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  CheckCircleIcon,
  ClipboardIcon,
  ClockIcon,
  PlusIcon,
} from "@/components/Icons";

interface Question {
  id: number;
  question_type: string;
  stem: string;
  options: string | null;
  points: number | null;
  order_index: number | null;
}

interface Option {
  text: string;
}

interface AttemptState {
  id: number;
  assessmentId: number;
  title: string;
  score: number | null;
  isComplete: boolean;
}

export default function AssessmentsPage() {
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [assessments, setAssessments] = useState<Assessment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [timeLimit, setTimeLimit] = useState("");
  const [isMockExam, setIsMockExam] = useState(false);
  const [titleError, setTitleError] = useState("");
  const [creating, setCreating] = useState(false);

  const [attempt, setAttempt] = useState<AttemptState | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [currentIndex, setCurrentIndex] = useState(0);
  const [loadingQuestions, setLoadingQuestions] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [attemptError, setAttemptError] = useState("");
  const [showResults, setShowResults] = useState(false);

  const loadAssessments = useCallback(async () => {
    try {
      const res = await apiFetch("/api/study/assessments");
      if (!res.ok) throw new Error("We could not load your assessments.");
      setAssessments((await res.json()) as Assessment[]);
      setError("");
    } catch (loadError) {
      setError(
        loadError instanceof Error ? loadError.message : "We could not load your assessments."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch("/api/study/assessments");
        if (!res.ok) throw new Error("We could not load your assessments.");
        const data = (await res.json()) as Assessment[];
        if (!cancelled) {
          setAssessments(data);
          setError("");
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error ? loadError.message : "We could not load your assessments."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, isAuthenticated]);

  function retryLoad() {
    setLoading(true);
    void loadAssessments();
  }

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) {
      setTitleError("Enter a title for the assessment.");
      return;
    }
    setCreating(true);
    setTitleError("");
    try {
      const res = await apiFetch("/api/study/assessments", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: trimmed,
          description: description.trim() || null,
          time_limit_minutes: timeLimit ? Number(timeLimit) : null,
          is_mock_exam: isMockExam,
        }),
      });
      if (!res.ok) throw new Error("We could not create the assessment.");
      const assessment = (await res.json()) as Assessment;
      setAssessments((current) => [assessment, ...current]);
      setCreateOpen(false);
      setTitle("");
      setDescription("");
      setTimeLimit("");
      setIsMockExam(false);
    } catch (createError) {
      setTitleError(
        createError instanceof Error ? createError.message : "We could not create the assessment."
      );
    } finally {
      setCreating(false);
    }
  }

  async function startAttempt(assessment: Assessment) {
    setAttemptError("");
    setError("");
    try {
      const res = await apiFetch(`/api/study/assessments/${assessment.id}/attempts`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      });
      if (!res.ok) throw new Error("We could not start this assessment.");
      const data = (await res.json()) as { id: number };
      setAttempt({
        id: data.id,
        assessmentId: assessment.id,
        title: assessment.title,
        score: null,
        isComplete: false,
      });
      setAnswers({});
      setCurrentIndex(0);
      setShowResults(false);
      setLoadingQuestions(true);
      try {
        const questionsRes = await apiFetch(
          `/api/study/assessments/${assessment.id}/questions`
        );
        if (!questionsRes.ok) throw new Error("We could not load the questions.");
        setQuestions((await questionsRes.json()) as Question[]);
      } finally {
        setLoadingQuestions(false);
      }
    } catch (startError) {
      setAttemptError(
        startError instanceof Error ? startError.message : "We could not start this assessment."
      );
    }
  }

  function parseOptions(options: string | null): Option[] {
    if (!options) return [];
    try {
      const parsed = JSON.parse(options) as Array<{ text?: string } | string>;
      return parsed
        .map((item) => (typeof item === "string" ? item : item.text ?? ""))
        .filter(Boolean)
        .map((text) => ({ text }));
    } catch {
      return [];
    }
  }

  async function saveAnswer(question: Question) {
    if (!attempt) return true;
    const answer = answers[question.id];
    if (answer === undefined) return true;
    try {
      const res = await apiFetch(`/api/study/attempts/${attempt.id}/answers`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: question.id, answer_text: answer }),
      });
      if (!res.ok) throw new Error("We could not save your answer.");
      return true;
    } catch (saveError) {
      setAttemptError(
        saveError instanceof Error ? saveError.message : "We could not save your answer."
      );
      return false;
    }
  }

  async function goToQuestion(nextIndex: number) {
    const current = questions[currentIndex];
    if (current) {
      const saved = await saveAnswer(current);
      if (!saved) return;
    }
    setAttemptError("");
    setCurrentIndex(nextIndex);
  }

  async function finishAttempt() {
    if (!attempt) return;
    const current = questions[currentIndex];
    if (current) {
      const saved = await saveAnswer(current);
      if (!saved) return;
    }
    setSubmitting(true);
    setAttemptError("");
    try {
      const res = await apiFetch(`/api/study/attempts/${attempt.id}/complete`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      });
      if (!res.ok) throw new Error("We could not submit the assessment.");
      const data = (await res.json()) as { score: number | null };
      setAttempt((current) => (current ? { ...current, score: data.score, isComplete: true } : current));
      setShowResults(true);
      void loadAssessments();
    } catch (finishError) {
      setAttemptError(
        finishError instanceof Error ? finishError.message : "We could not submit the assessment."
      );
    } finally {
      setSubmitting(false);
    }
  }

  function exitAttempt() {
    setAttempt(null);
    setQuestions([]);
    setAnswers({});
    setShowResults(false);
    setAttemptError("");
  }

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="5xl">
          <ListSkeleton count={3} />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="This workspace could not finish loading. Retry to reconnect." />
      </Shell>
    );
  }

  if (attempt) {
    const current = questions[currentIndex];
    const total = questions.length;
    const answeredCount = questions.filter((question) => (answers[question.id] ?? "") !== "").length;
    const currentOptions = current ? parseOptions(current.options) : [];
    const score = attempt.score;

    return (
      <Shell>
        <PageContainer width="3xl">
          <div className="mb-6 flex items-center justify-between gap-4">
            <Button variant="ghost" size="sm" onClick={exitAttempt}>
              <ArrowLeftIcon size={16} />
              Back to assessments
            </Button>
            {!showResults ? (
              <p className="text-sm text-muted" aria-live="polite">
                {answeredCount} of {total} answered
              </p>
            ) : null}
          </div>

          {attemptError ? (
            <Alert tone="error" className="mb-5">
              {attemptError}
            </Alert>
          ) : null}

          {showResults ? (
            <div className="rounded-xl border border-border bg-surface p-8 text-center">
              <div className="mx-auto mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-surface-secondary text-ink">
                <CheckCircleIcon size={24} />
              </div>
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-muted">
                Assessment complete
              </p>
              <h1 className="mt-2 font-editorial text-2xl font-semibold text-ink">
                {attempt.title}
              </h1>
              <p className="mt-6 font-editorial text-5xl font-semibold text-ink">
                {score === null ? "—" : `${Math.round(score)}%`}
              </p>
              <p className="mt-2 text-sm text-muted">
                {answeredCount} of {total} questions answered
              </p>
              <div className="mt-7 flex flex-wrap justify-center gap-3">
                <Button variant="secondary" onClick={exitAttempt}>
                  Back to assessments
                </Button>
                {score !== null && score < 100 ? (
                  <Button
                    onClick={() => {
                      const assessment = assessments.find((item) => item.id === attempt.assessmentId);
                      if (assessment) void startAttempt(assessment);
                    }}
                  >
                    Try again
                  </Button>
                ) : null}
              </div>
            </div>
          ) : loadingQuestions ? (
            <ListSkeleton count={2} />
          ) : total === 0 ? (
            <EmptyState
              icon={<ClipboardIcon size={22} />}
              title="This assessment has no questions yet"
              description="Questions need to be added before this assessment can be taken. Return to the assessment list and try another assessment."
              action={
                <Button variant="secondary" onClick={exitAttempt}>
                  Back to assessments
                </Button>
              }
            />
          ) : current ? (
            <div className="rounded-xl border border-border bg-surface p-6 sm:p-8">
              <div className="mb-6">
                <div className="mb-2 flex items-center justify-between text-xs text-muted">
                  <span>
                    Question {currentIndex + 1} of {total}
                  </span>
                  {current.points ? <span>{current.points} points</span> : null}
                </div>
                <div
                  className="h-1.5 w-full overflow-hidden rounded-full bg-surface"
                  role="progressbar"
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={Math.round(((currentIndex + 1) / total) * 100)}
                  aria-label="Assessment progress"
                >
                  <div
                    className="h-full rounded-full bg-navy transition-all duration-300 motion-reduce:transition-none"
                    style={{ width: `${Math.round(((currentIndex + 1) / total) * 100)}%` }}
                  />
                </div>
              </div>

              <fieldset>
                <legend className="font-editorial text-xl font-semibold leading-snug text-ink">
                  {current.stem}
                </legend>

                {current.question_type === "multiple_choice" && currentOptions.length > 0 ? (
                  <div className="mt-5 space-y-2.5">
                    {currentOptions.map((option, index) => {
                      const inputId = `question-${current.id}-option-${index}`;
                      const checked = answers[current.id] === option.text;
                      return (
                        <label
                          key={inputId}
                          htmlFor={inputId}
                          className={`flex cursor-pointer items-start gap-3 rounded-lg border px-4 py-3 text-sm transition-colors ${
                            checked
                              ? "border-border bg-blue-light text-ink"
                              : "border-border bg-surface text-ink hover:bg-surface/60"
                          }`}
                        >
                          <input
                            id={inputId}
                            type="radio"
                            name={`question-${current.id}`}
                            value={option.text}
                            checked={checked}
                            onChange={() =>
                              setAnswers((currentAnswers) => ({
                                ...currentAnswers,
                                [current.id]: option.text,
                              }))
                            }
                            className="mt-0.5 h-4 w-4 accent-blue"
                          />
                          <span className="leading-relaxed">{option.text}</span>
                        </label>
                      );
                    })}
                  </div>
                ) : (
                  <div className="mt-5">
                    <label
                      htmlFor={`question-${current.id}-text`}
                      className="mb-1.5 block text-sm font-medium text-ink"
                    >
                      Your answer
                    </label>
                    <input
                      id={`question-${current.id}-text`}
                      type="text"
                      value={answers[current.id] ?? ""}
                      onChange={(event) =>
                        setAnswers((currentAnswers) => ({
                          ...currentAnswers,
                          [current.id]: event.target.value,
                        }))
                      }
                      className={inputClasses}
                      placeholder="Type your answer…"
                      autoComplete="off"
                    />
                  </div>
                )}
              </fieldset>

              <div className="mt-7 flex items-center justify-between gap-3 border-t border-border pt-5">
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => void goToQuestion(currentIndex - 1)}
                  disabled={currentIndex === 0 || submitting}
                >
                  <ArrowLeftIcon size={16} />
                  Previous
                </Button>
                {currentIndex + 1 >= total ? (
                  <Button type="button" onClick={() => void finishAttempt()} loading={submitting}>
                    Finish assessment
                  </Button>
                ) : (
                  <Button
                    type="button"
                    onClick={() => void goToQuestion(currentIndex + 1)}
                    disabled={submitting}
                  >
                    Next question
                    <ArrowRightIcon size={16} />
                  </Button>
                )}
              </div>
            </div>
          ) : null}
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="5xl">
        <PageHeader
          eyebrow="Study"
          title="Assessments"
          description="Practice quizzes and mock exams. Answers are graded against the assessment key and contribute evidence to your topic mastery."
          meta={
            !loading ? (
              <p className="text-sm text-muted">
                {assessments.length} {assessments.length === 1 ? "assessment" : "assessments"}
              </p>
            ) : null
          }
          actions={
            <Button onClick={() => setCreateOpen(true)}>
              <PlusIcon size={17} />
              New assessment
            </Button>
          }
        />

        {error ? (
          <Alert tone="error" title="Assessments unavailable" className="mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <span>{error}</span>
              <button
                type="button"
                onClick={retryLoad}
                className="font-semibold underline underline-offset-4 hover:text-ink"
              >
                Try again
              </button>
            </div>
          </Alert>
        ) : null}

        {attemptError ? <Alert tone="error" className="mb-6">{attemptError}</Alert> : null}

        {loading ? (
          <ListSkeleton count={3} />
        ) : assessments.length === 0 ? (
          <EmptyState
            icon={<ClipboardIcon size={22} />}
            title="No assessments yet"
            description="Create a quiz or mock exam, then take an attempt to check your understanding."
            action={
              <Button onClick={() => setCreateOpen(true)}>
                <PlusIcon size={17} />
                Create your first assessment
              </Button>
            }
          />
        ) : (
          <ul className="space-y-4">
            {assessments.map((assessment) => (
              <li key={assessment.id} className="rounded-xl border border-border bg-surface p-5 sm:p-6">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="font-editorial text-lg font-semibold text-ink">
                        {assessment.title}
                      </h2>
                      <Badge tone={assessment.is_mock_exam ? "warm" : "neutral"}>
                        {assessment.is_mock_exam ? "Mock exam" : "Quiz"}
                      </Badge>
                    </div>
                    <p className="mt-1 max-w-2xl text-sm leading-relaxed text-muted">
                      {assessment.description || "No description provided."}
                    </p>
                    <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
                      <span>{assessment.course_id ? `Course #${assessment.course_id}` : "General"}</span>
                      <span>Created {formatDate(assessment.created_at)}</span>
                      {assessment.time_limit_minutes ? (
                        <span className="inline-flex items-center gap-1">
                          <ClockIcon size={13} />
                          {assessment.time_limit_minutes} minute limit
                        </span>
                      ) : null}
                    </div>
                  </div>
                  <Button onClick={() => void startAttempt(assessment)} className="shrink-0">
                    Start attempt
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </PageContainer>

      <Dialog
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="New assessment"
        description="Set up a quiz or mock exam. Questions are added to the assessment before it is taken."
        size="md"
      >
        <form onSubmit={handleCreate} noValidate className="space-y-5">
          <Field id="assessment-title" label="Title" required error={titleError}>
            {(props) => (
              <input
                {...props}
                data-autofocus
                value={title}
                onChange={(event) => {
                  setTitle(event.target.value);
                  if (titleError) setTitleError("");
                }}
                className={inputClasses}
                placeholder="e.g. Calculus midterm practice"
                autoComplete="off"
              />
            )}
          </Field>
          <Field id="assessment-description" label="Description" hint="Optional.">
            {(props) => (
              <textarea
                {...props}
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                rows={3}
                className={inputClasses}
                placeholder="What this assessment covers"
              />
            )}
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field id="assessment-time" label="Time limit" hint="Minutes. Leave blank for none.">
              {(props) => (
                <input
                  {...props}
                  type="number"
                  min={1}
                  max={600}
                  value={timeLimit}
                  onChange={(event) => setTimeLimit(event.target.value)}
                  className={inputClasses}
                  placeholder="e.g. 45"
                />
              )}
            </Field>
            <div className="flex items-end pb-2">
              <label className="flex items-center gap-2.5 text-sm text-ink">
                <input
                  type="checkbox"
                  checked={isMockExam}
                  onChange={(event) => setIsMockExam(event.target.checked)}
                  className="h-4 w-4 accent-blue"
                />
                Mark as a mock exam
              </label>
            </div>
          </div>
          <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setCreateOpen(false)}
              disabled={creating}
            >
              Cancel
            </Button>
            <Button type="submit" loading={creating}>
              Create assessment
            </Button>
          </div>
        </form>
      </Dialog>
    </Shell>
  );
}
