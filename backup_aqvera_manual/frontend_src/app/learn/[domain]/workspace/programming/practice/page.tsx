"use client";

import { useEffect, useState, useCallback } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { Textarea } from "@/components/Textarea";
import { Input } from "@/components/Input";
import { useAdaptiveLearningApi } from "@/lib/api";
import { useAuth } from "@/components/AuthContext";

interface PracticeProblemInput {
  problemId: string;
  title: string;
  description: string;
  language?: string;
  difficulty?: string;
}

export default function PracticePage() {
  const { isGuest } = useAuth();
  const api = useAdaptiveLearningApi();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [stage, setStage] = useState<"start" | "coding" | "feedback">("start");

  // Problem input state
  const [problemId, setProblemId] = useState("PRG-P-001");
  const [problemTitle, setProblemTitle] = useState("Sum of two numbers");
  const [problemDescription, setProblemDescription] = useState(
    "Write a function that takes two numbers and returns their sum.",
  );
  const [language, setLanguage] = useState("python");
  const [difficulty, setDifficulty] = useState("beginner");

  // Coding state
  const [attemptId, setAttemptId] = useState<number | null>(null);
  const [code, setCode] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Feedback state
  const [result, setResult] = useState<string | null>(null);
  const [feedbackText, setFeedbackText] = useState<string | null>(null);
  const [learningPoint, setLearningPoint] = useState<string | null>(null);
  const [nextStep, setNextStep] = useState<string | null>(null);
  const [isComplete, setIsComplete] = useState<boolean | null>(null);

  // Hint state
  const [hintLevel, setHintLevel] = useState(1);
  const [hint, setHint] = useState<string | null>(null);
  const [hintLoading, setHintLoading] = useState(false);

  const startAttempt = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.practiceStart(
        problemId,
        problemTitle,
        problemDescription,
        language,
        difficulty,
      );
      if (!res.success) {
        setError(res.error || "Failed to start practice attempt.");
        return;
      }
      setAttemptId(res.attemptId ?? null);
      setStage("coding");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start practice attempt.");
    } finally {
      setLoading(false);
    }
  }, [api, problemId, problemTitle, problemDescription, language, difficulty]);

  const submitCode = useCallback(async () => {
    if (attemptId === null) return;
    setSubmitting(true);
    setError("");
    try {
      const res = await api.practiceSubmit(attemptId, code, language);
      if (!res.success) {
        setError(res.error || "Failed to submit code.");
        return;
      }
      setResult(res.result ?? null);
      setFeedbackText(res.feedbackText ?? null);
      setLearningPoint(res.learningPoint ?? null);
      setNextStep(res.nextStep ?? null);
      setIsComplete(res.isComplete ?? null);
      setStage("feedback");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit code.");
    } finally {
      setSubmitting(false);
    }
  }, [api, attemptId, code, language]);

  const getHint = useCallback(async () => {
    if (attemptId === null) return;
    setHintLoading(true);
    setError("");
    try {
      const res = await api.practiceHint(attemptId, hintLevel);
      if (!res.success) {
        setError(res.error || "Failed to get hint.");
        return;
      }
      setHint(res.hint ?? null);
      setHintLevel((l) => l + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to get hint.");
    } finally {
      setHintLoading(false);
    }
  }, [api, attemptId, hintLevel]);

  const reset = () => {
    setStage("start");
    setError("");
    setResult(null);
    setFeedbackText(null);
    setLearningPoint(null);
    setNextStep(null);
    setIsComplete(null);
    setHint(null);
    setHintLevel(1);
    setAttemptId(null);
    setCode("");
  };

  if (isGuest) {
    return (
      <Shell>
        <PageContainer>
          <PageHeader title="Guided Practice" subtitle="Practice programming problems" />
          <Alert variant="info" title="Sign in to practice">
            Please sign in to start guided programming practice.
          </Alert>
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer>
        <PageHeader
          title="Guided Practice"
          subtitle="Step-by-step programming problem solving"
        />

        {error && (
          <Alert variant="destructive" title="Error">{error}</Alert>
        )}

        {stage === "start" && (
          <section className="space-y-4">
            <div className="bg-surface border border-border rounded-lg p-6">
              <h3 className="text-lg font-semibold text-ink mb-4">Start a practice problem</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm text-muted mb-1">Problem ID</label>
                  <Input
                    value={problemId}
                    onChange={(e) => setProblemId(e.target.value)}
                    placeholder="e.g. PRG-P-001"
                  />
                </div>
                <div>
                  <label className="block text-sm text-muted mb-1">Title</label>
                  <Input
                    value={problemTitle}
                    onChange={(e) => setProblemTitle(e.target.value)}
                    placeholder="e.g. Sum of two numbers"
                  />
                </div>
                <div>
                  <label className="block text-sm text-muted mb-1">Language</label>
                  <Input
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    placeholder="python"
                  />
                </div>
                <div>
                  <label className="block text-sm text-muted mb-1">Difficulty</label>
                  <Input
                    value={difficulty}
                    onChange={(e) => setDifficulty(e.target.value)}
                    placeholder="beginner"
                  />
                </div>
                <div className="col-span-3">
                  <label className="block text-sm text-muted mb-1">Description</label>
                  <Textarea
                    value={problemDescription}
                    onChange={(e) => setProblemDescription(e.target.value)}
                    placeholder="Describe the problem to solve"
                    rows={3}
                  />
                </div>
              </div>
              <Button
                variant="primary"
                onClick={startAttempt}
                disabled={loading}
              >
                {loading ? "Starting..." : "Start Practice"}
              </Button>
            </div>
          </section>
        )}

        {stage === "coding" && attemptId !== null && (
          <section className="space-y-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-ink">Problem: {problemTitle}</h3>
              <Button variant="outline" onClick={reset}>
                Start Over
              </Button>
            </div>
            <div className="bg-surface border border-border rounded-lg p-6">
              <label className="block text-sm text-muted mb-2">Your code</label>
              <Textarea
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="Write your solution here..."
                rows={12}
                className="font-mono text-sm"
              />
              <div className="mt-4 flex items-center gap-2">
                <Button variant="primary" onClick={submitCode} disabled={submitting}>
                  {submitting ? "Submitting..." : "Submit Code"}
                </Button>
                <Button
                  variant="secondary"
                  onClick={getHint}
                  disabled={hintLoading}
                >
                  {hintLoading ? "Getting hint..." : `Get Hint (Level ${hintLevel})`}
                </Button>
              </div>
              {hint && (
                <div className="mt-4 p-4 bg-orange-light border border-orange rounded">
                  <p className="text-sm text-orange-dark">{hint}</p>
                </div>
              )}
            </div>
          </section>
        )}

        {stage === "feedback" && (
          <section className="space-y-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-ink">Result</h3>
              <Button variant="outline" onClick={reset}>
                Try Another
              </Button>
            </div>
            <div className="bg-surface border border-border rounded-lg p-6">
              <div className="flex items-center gap-3 mb-4">
                <span
                  className={`px-3 py-1 rounded-full text-xs font-semibold ${
                    result === "correct"
                      ? "bg-success-fill text-success-text"
                      : result === "partially_correct"
                        ? "bg-warning-fill text-warning-text"
                        : result === "incorrect"
                          ? "bg-surface text-orange"
                          : "bg-muted text-muted"
                  }`}
                >
                  {result ?? "unknown"}
                </span>
                {isComplete && (
                  <span className="px-3 py-1 rounded-full text-xs font-semibold bg-muted text-muted">
                    Attempt complete
                  </span>
                )}
              </div>
              {feedbackText && (
                <div className="mb-4">
                  <h4 className="text-sm font-semibold text-ink mb-1">Feedback</h4>
                  <p className="text-muted">{feedbackText}</p>
                </div>
              )}
              {learningPoint && (
                <div className="mb-4">
                  <h4 className="text-sm font-semibold text-ink mb-1">Learning point</h4>
                  <p className="text-muted">{learningPoint}</p>
                </div>
              )}
              {nextStep && (
                <div className="mb-4">
                  <h4 className="text-sm font-semibold text-ink mb-1">Next step</h4>
                  <p className="text-muted">{nextStep}</p>
                </div>
              )}
            </div>
          </section>
        )}
      </PageContainer>
    </Shell>
  );
}
