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

interface AssessmentQuestionInput {
  id: string;
  title: string;
  prompt: string;
  language?: string;
  difficulty?: string;
  questionType?: string;
}

export default function AssessmentPage() {
  const { isGuest } = useAuth();
  const api = useAdaptiveLearningApi();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [stage, setStage] = useState<"start" | "answering" | "results">("start");

  // Assessment input state
  const [blueprintId, setBlueprintId] = useState("PRG-A-001");
  const [assessmentTitle, setAssessmentTitle] = useState("Programming Assessment");
  const [questionCount, setQuestionCount] = useState(1);
  const [questions, setQuestions] = useState<AssessmentQuestionInput[]>([
    {
      id: "q-1",
      title: "Question 1",
      prompt: "What is the output of this code?",
      language: "python",
      difficulty: "beginner",
      questionType: "short_answer",
    },
  ]);

  // Answering state
  const [attemptId, setAttemptId] = useState<number | null>(null);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [submittingAnswer, setSubmittingAnswer] = useState(false);

  // Results state
  const [results, setResults] = useState<Array<{
    questionId: string;
    result: string | null;
    score: number | null;
    feedback: string | null;
    confidence: string | null;
  }>>([]);

  const addQuestion = () => {
    const nextId = `q-${questions.length + 1}`;
    setQuestions([
      ...questions,
      {
        id: nextId,
        title: `Question ${questions.length + 1}`,
        prompt: "",
        language: "python",
        difficulty: "beginner",
        questionType: "short_answer",
      },
    ]);
  };

  const removeQuestion = (index: number) => {
    if (questions.length <= 1) return;
    setQuestions(questions.filter((_, i) => i !== index));
  };

  const startAssessment = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.assessmentStart(
        blueprintId,
        assessmentTitle,
        questions.map((q) => ({
          id: q.id,
          title: q.title,
          prompt: q.prompt,
          language: q.language,
          difficulty: q.difficulty,
          questionType: q.questionType,
        })),
      );
      if (!res.success) {
        setError(res.error || "Failed to start assessment.");
        return;
      }
      setAttemptId(res.attemptId ?? null);
      setStage("answering");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start assessment.");
    } finally {
      setLoading(false);
    }
  }, [api, blueprintId, assessmentTitle, questions]);

  const submitAnswer = useCallback(async () => {
    if (attemptId === null) return;
    const q = questions[currentQuestionIndex];
    setSubmittingAnswer(true);
    setError("");
    try {
      const res = await api.assessmentSubmit(
        attemptId,
        q.id,
        answers[q.id] ?? null,
        null,
        q.language,
      );
      if (!res.success) {
        setError(res.error || "Failed to submit answer.");
        return;
      }
      setResults((prev) => {
        const existing = prev.find((r) => r.questionId === q.id);
        const updated = {
          questionId: q.id,
          result: res.result ?? null,
          score: res.score ?? null,
          feedback: res.feedback ?? null,
          confidence: res.confidence ?? null,
        };
        if (existing) {
          return prev.map((r) => (r.questionId === q.id ? updated : r));
        }
        return [...prev, updated];
      });
      if (currentQuestionIndex < questions.length - 1) {
        setCurrentQuestionIndex((i) => i + 1);
      } else {
        setStage("results");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit answer.");
    } finally {
      setSubmittingAnswer(false);
    }
  }, [api, attemptId, questions, currentQuestionIndex, answers]);

  const reset = () => {
    setStage("start");
    setError("");
    setAttemptId(null);
    setCurrentQuestionIndex(0);
    setAnswers({});
    setResults([]);
  };

  if (isGuest) {
    return (
      <Shell>
        <PageContainer>
          <PageHeader title="Assessment" subtitle="Programming knowledge assessment" />
          <Alert variant="info" title="Sign in to take assessments">
            Please sign in to take programming assessments.
          </Alert>
        </PageContainer>
      </Shell>
    );
  }

  const currentQ = questions[currentQuestionIndex];

  return (
    <Shell>
      <PageContainer>
        <PageHeader
          title="Assessment"
          subtitle="Evaluate your programming knowledge"
        />

        {error && (
          <Alert variant="destructive" title="Error">{error}</Alert>
        )}

        {stage === "start" && (
          <section className="space-y-4">
            <div className="bg-surface border border-border rounded-lg p-6">
              <h3 className="text-lg font-semibold text-ink mb-4">Create assessment</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm text-muted mb-1">Blueprint ID</label>
                  <Input
                    value={blueprintId}
                    onChange={(e) => setBlueprintId(e.target.value)}
                    placeholder="e.g. PRG-A-001"
                  />
                </div>
                <div>
                  <label className="block text-sm text-muted mb-1">Title</label>
                  <Input
                    value={assessmentTitle}
                    onChange={(e) => setAssessmentTitle(e.target.value)}
                    placeholder="e.g. Python Basics Quiz"
                  />
                </div>
                <div>
                  <label className="block text-sm text-muted mb-1">Question count</label>
                  <Input
                    type="number"
                    value={questionCount}
                    onChange={(e) => setQuestionCount(Math.max(1, parseInt(e.target.value) || 1))}
                    min="1"
                  />
                </div>
              </div>
              <div className="mt-4">
                <label className="block text-sm text-muted mb-2">Questions</label>
                {questions.map((q, idx) => (
                  <div key={q.id} className="border border-border rounded p-3 mb-2">
                    <div className="flex items-center justify-between mb-2">
                      <label className="text-sm font-medium text-ink">{q.title}</label>
                      <Button variant="ghost" size="sm" onClick={() => removeQuestion(idx)}>
                        Remove
                      </Button>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                      <div>
                        <label className="block text-xs text-muted mb-1">Prompt</label>
                        <Input
                          value={q.prompt}
                          onChange={(e) => {
                            const next = [...questions];
                            next[idx].prompt = e.target.value;
                            setQuestions(next);
                          }}
                          placeholder="Question text"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-muted mb-1">Language</label>
                        <Input
                          value={q.language}
                          onChange={(e) => {
                            const next = [...questions];
                            next[idx].language = e.target.value;
                            setQuestions(next);
                          }}
                          placeholder="python"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-muted mb-1">Type</label>
                        <Input
                          value={q.questionType}
                          onChange={(e) => {
                            const next = [...questions];
                            next[idx].questionType = e.target.value;
                            setQuestions(next);
                          }}
                          placeholder="short_answer"
                        />
                      </div>
                    </div>
                  </div>
                ))}
                <Button variant="secondary" size="sm" onClick={addQuestion}>
                  Add Question
                </Button>
              </div>
              <Button
                variant="primary"
                onClick={startAssessment}
                disabled={loading}
              >
                {loading ? "Starting..." : "Start Assessment"}
              </Button>
            </div>
          </section>
        )}

        {stage === "answering" && attemptId !== null && (
          <section className="space-y-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-ink">
                Question {currentQuestionIndex + 1} of {questions.length}
              </h3>
              <Button variant="outline" onClick={reset}>
                Start Over
              </Button>
            </div>
            <div className="bg-surface border border-border rounded-lg p-6">
              <label className="block text-sm text-muted mb-2">{currentQ.title}</label>
              <p className="text-muted mb-4">{currentQ.prompt}</p>
              <Textarea
                value={answers[currentQ.id] ?? ""}
                onChange={(e) => {
                  setAnswers({ ...answers, [currentQ.id]: e.target.value });
                }}
                placeholder="Your answer..."
                rows={6}
              />
              <div className="mt-4 flex items-center gap-2">
                <Button
                  variant="primary"
                  onClick={submitAnswer}
                  disabled={submittingAnswer}
                >
                  {submittingAnswer ? "Submitting..." : "Submit Answer"}
                </Button>
                {currentQuestionIndex < questions.length - 1 && (
                  <span className="text-xs text-muted ml-auto">
                    {currentQuestionIndex + 1} / {questions.length}
                  </span>
                )}
              </div>
            </div>
          </section>
        )}

        {stage === "results" && (
          <section className="space-y-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-ink">Assessment Results</h3>
              <Button variant="outline" onClick={reset}>
                New Assessment
              </Button>
            </div>
            <div className="bg-surface border border-border rounded-lg p-6">
              {results.length > 0 && (
                <div className="space-y-3">
                  {results.map((r) => (
                    <div key={r.questionId} className="p-3 border border-border rounded">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-sm font-medium text-ink">{r.questionId}</span>
                        <span
                          className={`px-2 py-0.5 rounded text-xs font-semibold ${
                            r.result === "correct"
                              ? "bg-success-fill text-success-text"
                              : r.result === "partially_correct"
                                ? "bg-warning-fill text-warning-text"
                                : r.result === "incorrect"
                                  ? "bg-surface text-orange"
                                  : "bg-muted text-muted"
                          }`}
                        >
                          {r.result ?? "pending"}
                        </span>
                      </div>
                      {r.score != null && (
                        <p className="text-sm text-muted">Score: {r.score}</p>
                      )}
                      {r.feedback && (
                        <p className="text-sm text-muted">{r.feedback}</p>
                      )}
                    </div>
                  ))}
                </div>
              )}
              {results.length === 0 && (
                <Alert variant="info" title="No results">
                  No assessment results recorded yet.
                </Alert>
              )}
            </div>
          </section>
        )}
      </PageContainer>
    </Shell>
  );
}
