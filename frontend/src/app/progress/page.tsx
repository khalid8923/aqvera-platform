"use client";

import { useCallback, useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Alert } from "@/components/Alert";
import { EmptyState } from "@/components/EmptyState";
import { ListSkeleton } from "@/components/Skeleton";
import { LinkButton } from "@/components/Button";
import { useAuth } from "@/components/AuthContext";
import { formatRelativeTime } from "@/lib/format";
import type { Enrollment, StudyRecommendation, TopicMastery } from "@/lib/types";
import { ChartIcon } from "@/components/Icons";

export default function ProgressPage() {
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [mastery, setMastery] = useState<TopicMastery[]>([]);
  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [recommendations, setRecommendations] = useState<StudyRecommendation[]>([]);
  const [topicsById, setTopicsById] = useState<
    Map<number, { title: string; course_id: number }>
  >(new Map());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadMastery = useCallback(async () => {
    try {
      const res = await apiFetch("/api/study/mastery");
      if (!res.ok) throw new Error("We could not load your progress.");
      setMastery((await res.json()) as TopicMastery[]);
      setError("");
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "We could not load your progress.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  const loadEnrollments = useCallback(async () => {
    try {
      const res = await apiFetch("/api/courses/enrollments");
      if (!res.ok) throw new Error("We could not load your courses.");
      setEnrollments((await res.json()) as Enrollment[]);
    } catch {
      // Enrollments are optional; an empty list just means nothing started yet.
      setEnrollments([]);
    }
  }, [apiFetch]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        const [masteryRes, enrollmentsRes, recommendationsRes] =
          await Promise.all([
            apiFetch("/api/study/mastery"),
            apiFetch("/api/courses/enrollments"),
            apiFetch("/api/student/recommendations"),
          ]);
        if (!masteryRes.ok) throw new Error("We could not load your progress.");
        const masteryData = (await masteryRes.json()) as TopicMastery[];
        if (cancelled) return;
        setMastery(masteryData);
        setError("");
        if (enrollmentsRes.ok) {
          const enrollmentData = (await enrollmentsRes.json()) as Enrollment[];
          setEnrollments(enrollmentData);
          // Resolve topic titles for recommendations by fetching topics per course.
          const topicMap = new Map<number, { title: string; course_id: number }>();
          await Promise.all(
            enrollmentData.map(async (enrollment) => {
              if (!enrollment.course) return;
              const topicsRes = await apiFetch(
                `/api/study/courses/${enrollment.course.id}/topics`
              );
              if (!topicsRes.ok) return;
              const topics = (await topicsRes.json()) as Array<{
                id: number;
                title: string;
                course_id: number;
              }>;
              for (const topic of topics) {
                topicMap.set(topic.id, {
                  title: topic.title,
                  course_id: topic.course_id,
                });
              }
            })
          );
          setTopicsById(topicMap);
        } else {
          setEnrollments([]);
        }
        if (recommendationsRes.ok) {
          setRecommendations((await recommendationsRes.json()) as StudyRecommendation[]);
        } else {
          setRecommendations([]);
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error ? loadError.message : "We could not load your progress."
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
    void loadMastery();
    void loadEnrollments();
  }

  const activeEnrollments = enrollments.filter((item) => item.status === "active");

  const average = mastery.length
    ? mastery.reduce((sum, item) => sum + item.estimated_mastery, 0) / mastery.length
    : null;
  const sorted = [...mastery].sort((a, b) => b.estimated_mastery - a.estimated_mastery);

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="4xl">
          <ListSkeleton count={4} />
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

  return (
    <Shell>
      <PageContainer width="4xl">
        <PageHeader
          eyebrow="Study"
          title="Progress"
          description="Evidence-based mastery across the topics you have studied. Estimates move when flashcard reviews and assessment answers are recorded, not from predictions alone."
          meta={
            !loading && mastery.length > 0 ? (
              <p className="text-sm text-muted">
                {mastery.length} assessed {mastery.length === 1 ? "topic" : "topics"}
              </p>
            ) : null
          }
        />

        {error ? (
          <Alert tone="error" title="Progress unavailable" className="mb-6">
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

        {/* Continue learning */}
        <section aria-labelledby="continue-heading" className="mb-8">
          <div className="mb-4 flex items-end justify-between gap-3">
            <div>
              <h2 id="continue-heading" className="font-editorial text-xl font-semibold text-ink">
                Continue learning
              </h2>
              <p className="mt-1 text-sm text-muted">
                Pick up a course where you left off.
              </p>
            </div>
            <LinkButton href="/courses">
              Browse course library
            </LinkButton>
          </div>

          {activeEnrollments.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border bg-surface px-6 py-12 text-center">
              <p className="text-sm font-medium text-ink">No courses in progress yet</p>
              <p className="mx-auto mt-1 max-w-sm text-sm leading-relaxed text-muted">
                Start a course from the library to begin tracking your learning.
              </p>
              <div className="mt-6">
                <LinkButton href="/courses">Explore courses</LinkButton>
              </div>
            </div>
          ) : (
            <ul className="space-y-3">
              {activeEnrollments.map((item) => {
                const course = item.course;
                if (!course) return null;
                const target = item.last_lesson_id
                  ? `/courses/${course.id}/lessons/${item.last_lesson_id}`
                  : `/courses/${course.id}`;
                return (
                  <li key={item.id} className="rounded-xl border border-border bg-surface p-5">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="min-w-0 flex items-center gap-3">
                        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                          Course
                        </span>
                        <h3 className="font-editorial text-lg font-semibold text-ink truncate">
                          {course?.title ?? "Untitled course"}
                        </h3>
                        {course?.subject_domain ? (
                          <p className="mt-0.5 text-xs text-muted">{course.subject_domain}</p>
                        ) : null}
                      </div>
                      <div className="flex items-center gap-2">
                        {item.last_accessed_at ? (
                          <span className="text-xs text-muted">
                            Last accessed {formatRelativeTime(item.last_accessed_at)}
                          </span>
                        ) : null}
                        <LinkButton href={target}>Continue learning</LinkButton>
                      </div>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        {loading ? (
          <ListSkeleton count={4} />
        ) : mastery.length === 0 ? (
          <EmptyState
            icon={<ChartIcon size={22} />}
            title="No mastery data yet"
            description="Complete an assessment or review flashcards to record study evidence. Mastery appears here once evidence exists."
            action={
              <>
                <LinkButton href="/assessments">Open assessments</LinkButton>
                <LinkButton href="/flashcards" variant="secondary">
                  Review flashcards
                </LinkButton>
              </>
            }
          />
        ) : (
          <>
            <section
              aria-labelledby="overall-heading"
              className="mb-8 rounded-xl border border-border bg-surface p-6"
            >
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div>
                  <h2 id="overall-heading" className="font-editorial text-xl font-semibold text-ink">
                    Overall mastery
                  </h2>
                  <p className="mt-1 text-sm text-muted">
                    Average across {mastery.length} assessed{" "}
                    {mastery.length === 1 ? "topic" : "topics"}
                  </p>
                </div>
                <p className="font-editorial text-4xl font-semibold text-ink">
                  {Math.round((average ?? 0) * 100)}%
                </p>
              </div>
              <div className="mt-5">
                <div
                  className="h-2 w-full overflow-hidden rounded-full bg-surface"
                  role="progressbar"
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={Math.round((average ?? 0) * 100)}
                  aria-label="Overall mastery"
                >
                  <div
                    className="h-full rounded-full bg-navy"
                    style={{ width: `${Math.round((average ?? 0) * 100)}%` }}
                  />
                </div>
              </div>
            </section>

            <section aria-labelledby="topics-heading">
              <h2 id="topics-heading" className="mb-3 text-xs font-semibold uppercase tracking-[0.14em] text-muted">
                Topics by mastery
              </h2>
              <ul className="space-y-3">
                {sorted.map((item) => (
                  <li key={item.topic_id} className="rounded-xl border border-border bg-surface p-5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="font-editorial text-lg font-semibold text-ink">
                        Topic #{item.topic_id}
                      </h3>
                      <p className="text-xs text-muted">
                        {item.evidence_count} evidence {item.evidence_count === 1 ? "point" : "points"}
                        {item.last_interaction_at
                          ? ` · updated ${formatRelativeTime(item.last_interaction_at)}`
                          : ""}
                      </p>
                    </div>
                    <div className="mt-3">
                      <div
                        className="h-2 w-full overflow-hidden rounded-full bg-surface"
                        role="progressbar"
                        aria-valuemin={0}
                        aria-valuemax={100}
                        aria-valuenow={Math.round(item.estimated_mastery * 100)}
                        aria-label={`Topic ${item.topic_id} mastery`}
                      >
                        <div
                          className="h-full rounded-full bg-navy"
                          style={{ width: `${Math.round(item.estimated_mastery * 100)}%` }}
                        />
                      </div>
                    </div>
                    <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-xs text-muted">
                      <div className="flex gap-1.5">
                        <dt>Mastery</dt>
                        <dd className="font-medium text-ink">
                          {Math.round(item.estimated_mastery * 100)}%
                        </dd>
                      </div>
                      <div className="flex gap-1.5">
                        <dt>Confidence</dt>
                        <dd className="font-medium text-ink">{Math.round(item.confidence * 100)}%</dd>
                      </div>
                    </dl>
                  </li>
                ))}
              </ul>
            </section>

            {recommendations.length > 0 ? (
              <section aria-labelledby="next-steps-heading" className="mt-8">
                <h2 id="next-steps-heading" className="font-editorial text-xl font-semibold text-ink mb-4">
                  Recommended next steps
                </h2>
                <p className="mt-1 mb-6 text-sm text-muted">
                  Grounded in your assessment evidence. Each step targets a topic below mastery.
                </p>
                <ul className="space-y-3">
                  {recommendations.map((rec) => {
                    const topic = topicsById.get(rec.topic_id ?? 0);
                    const target = topic
                      ? `/courses/${topic.course_id}`
                      : "/courses";
                    return (
                      <li
                        key={rec.id}
                        className="rounded-xl border border-border bg-surface p-5"
                      >
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div className="min-w-0 flex flex-col gap-1">
                            <div className="flex items-center gap-2">
                              <span
                                className={`inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-semibold ${
                                  rec.priority === "high"
                                    ? "border-orange/50 text-orange bg-orange/10"
                                    : "border-border text-muted"
                                }`}
                              >
                                {rec.priority === "high" ? "High priority" : "Medium priority"}
                              </span>
                              <span className="text-xs text-muted uppercase tracking-[0.12em]">
                                {rec.type.replaceAll("_", " ")}
                              </span>
                            </div>
                            <h3 className="font-editorial text-lg font-semibold text-ink">
                              {topic ? topic.title : `Topic ${rec.topic_id}`}
                            </h3>
                            <p className="mt-1 text-sm text-muted leading-relaxed">
                              {rec.reason}
                            </p>
                          </div>
                          <div className="flex items-end gap-2">
                            <p className="text-xs font-medium text-muted">
                              {rec.suggested_action}
                            </p>
                            <LinkButton
                              href={target}
                              size="sm"
                              className="whitespace-nowrap"
                            >
                              Open course
                            </LinkButton>
                          </div>
                        </div>
                      </li>
                    );
                  })}
                </ul>
              </section>
            ) : null}

            <p className="mt-6 rounded-lg border border-border bg-surface/60 px-4 py-3 text-xs leading-relaxed text-muted">
              Confidence reflects the amount and consistency of evidence behind a mastery estimate.
              A high mastery value with low confidence is provisional.
            </p>
          </>
        )}
      </PageContainer>
    </Shell>
  );
}
