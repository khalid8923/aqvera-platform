"use client";

import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import Link from "next/link";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Alert } from "@/components/Alert";
import { Badge } from "@/components/Badge";
import { LinkButton } from "@/components/Button";
import { Skeleton } from "@/components/Skeleton";
import { useAuth } from "@/components/AuthContext";
import type { Assessment, FlashcardDeck, Note, TopicMastery } from "@/lib/types";
import {
  ArrowRightIcon,
  CardsIcon,
  ChartIcon,
  ClipboardIcon,
  FolderIcon,
  NotebookIcon,
  PlusIcon,
} from "@/components/Icons";

interface Snapshot {
  notes: number;
  decks: number;
  assessments: number;
  mastery: number | null;
  evidence: number;
}

export default function LearningPage() {
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        setLoading(true);
        setError("");
        const [notesRes, decksRes, assessmentsRes, masteryRes] = await Promise.all([
          apiFetch("/api/study/notes"),
          apiFetch("/api/study/flashcards/decks"),
          apiFetch("/api/study/assessments"),
          apiFetch("/api/study/mastery"),
        ]);

        if (!notesRes.ok || !decksRes.ok || !assessmentsRes.ok) {
          throw new Error("We could not load your study summary.");
        }

        const notes = (await notesRes.json()) as Note[];
        const decks = (await decksRes.json()) as FlashcardDeck[];
        const assessments = (await assessmentsRes.json()) as Assessment[];
        const mastery = masteryRes.ok ? ((await masteryRes.json()) as TopicMastery[]) : [];
        const average = mastery.length
          ? mastery.reduce((sum, item) => sum + item.estimated_mastery, 0) / mastery.length
          : null;

        if (!cancelled) {
          setSnapshot({
            notes: notes.length,
            decks: decks.length,
            assessments: assessments.length,
            mastery: average,
            evidence: mastery.reduce((sum, item) => sum + item.evidence_count, 0),
          });
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "We could not load your study summary."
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

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="5xl">
          <Skeleton className="mb-8 h-28 w-full" />
          <div className="grid gap-5 sm:grid-cols-2">
            <Skeleton className="h-40 rounded-xl" />
            <Skeleton className="h-40 rounded-xl" />
          </div>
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

  const tools = [
    {
      href: "/notes",
      label: "Notes",
      description: "Capture summaries, questions, and key ideas.",
      icon: NotebookIcon,
      count: snapshot ? `${snapshot.notes} saved` : null,
    },
    {
      href: "/flashcards",
      label: "Flashcards",
      description: "Review with spaced repetition and track due cards.",
      icon: CardsIcon,
      count: snapshot ? `${snapshot.decks} decks` : null,
    },
    {
      href: "/assessments",
      label: "Assessments",
      description: "Practice quizzes and mock exams.",
      icon: ClipboardIcon,
      count: snapshot ? `${snapshot.assessments} available` : null,
    },
    {
      href: "/progress",
      label: "Progress",
      description: "See evidence-based mastery across topics.",
      icon: ChartIcon,
      count:
        snapshot?.mastery !== null && snapshot?.mastery !== undefined
          ? `${Math.round(snapshot.mastery * 100)}% average`
          : "No data yet",
    },
    {
      href: "/resources",
      label: "Study resources",
      description: "Upload and process the materials behind your courses.",
      icon: FolderIcon,
      count: null,
    },
  ];

  return (
    <Shell>
      <PageContainer width="5xl">
        <PageHeader
          eyebrow="Study"
          title="Study overview"
          description="A single place to move between your notes, reviews, assessments, and progress. Each tool reads and writes the same study record."
          actions={
            <LinkButton href="/courses">
              <PlusIcon size={16} />
              Manage courses
            </LinkButton>
          }
        />

        {error ? (
          <Alert tone="error" title="Summary unavailable" className="mb-6">
            {error}
          </Alert>
        ) : null}

        <section aria-labelledby="snapshot-heading" className="grid gap-5 sm:grid-cols-2">
          <div className="rounded-xl border border-border bg-surface p-6">
            <h2 id="snapshot-heading" className="font-editorial text-xl font-semibold text-ink">
              Mastery snapshot
            </h2>
            {loading ? (
              <div className="mt-4 space-y-2">
                <Skeleton className="h-8 w-24" />
                <Skeleton className="h-4 w-40" />
              </div>
            ) : snapshot?.mastery !== null && snapshot?.mastery !== undefined ? (
              <>
                <p className="mt-3 font-editorial text-4xl font-semibold text-ink">
                  {Math.round(snapshot.mastery * 100)}%
                </p>
                <p className="mt-1 text-sm text-muted">
                  Average across assessed topics · {snapshot.evidence} evidence points
                </p>
                <div className="mt-4">
                  <div
                    className="h-2 w-full overflow-hidden rounded-full bg-surface"
                    role="progressbar"
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={Math.round(snapshot.mastery * 100)}
                    aria-label="Average topic mastery"
                  >
                    <div
                      className="h-full rounded-full bg-navy"
                      style={{ width: `${Math.round(snapshot.mastery * 100)}%` }}
                    />
                  </div>
                </div>
                <LinkButton href="/progress" variant="secondary" size="sm" className="mt-5">
                  View progress
                  <ArrowRightIcon size={15} />
                </LinkButton>
              </>
            ) : (
              <>
                <p className="mt-3 text-sm leading-relaxed text-muted">
                  No mastery data yet. Complete an assessment or review flashcards to start
                  building an evidence-based estimate.
                </p>
                <LinkButton href="/assessments" variant="secondary" size="sm" className="mt-5">
                  Open assessments
                  <ArrowRightIcon size={15} />
                </LinkButton>
              </>
            )}
          </div>

          <div className="rounded-xl border border-border/25 bg-surface-secondary p-6">
            <h2 className="font-editorial text-xl font-semibold text-ink">How mastery is built</h2>
            <p className="mt-2 text-sm leading-relaxed text-ink">
              AQVERA estimates mastery from recorded study evidence, not from predictions alone.
              Flashcard reviews and assessment answers add evidence; the confidence value reflects
              how much evidence exists.
            </p>
            <Badge tone="neutral" className="mt-4">
              Evidence-based, not guessed
            </Badge>
          </div>
        </section>

        <section aria-labelledby="tools-heading" className="mt-10">
          <h2 id="tools-heading" className="font-editorial text-2xl font-semibold text-ink">
            Study tools
          </h2>
          <p className="mt-1 text-sm text-muted">
            Open a tool to continue. Counts reflect your current account data.
          </p>

          <ul className="mt-5 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {tools.map((tool) => {
              const Icon = tool.icon;
              return (
                <li key={tool.href}>
                  <LinkCard
                    href={tool.href}
                    label={tool.label}
                    description={tool.description}
                    count={tool.count}
                    icon={<Icon size={20} />}
                  />
                </li>
              );
            })}
          </ul>
        </section>

        <section aria-labelledby="next-heading" className="mt-10 rounded-xl border border-border bg-surface p-6">
          <h2 id="next-heading" className="font-editorial text-xl font-semibold text-ink">
            A focused next step
          </h2>
          <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">
            If you are unsure where to start, open your most recent course and add a note about what
            you studied today. Notes and flashcards stay connected to the same course workspace.
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <LinkButton href="/courses" variant="secondary">
              Open course library
            </LinkButton>
            <LinkButton href="/notes">
              Write a note
              <ArrowRightIcon size={15} />
            </LinkButton>
          </div>
        </section>
      </PageContainer>
    </Shell>
  );
}

function LinkCard({
  href,
  label,
  description,
  count,
  icon,
}: {
  href: string;
  label: string;
  description: string;
  count: string | null;
  icon: ReactNode;
}) {
  return (
    <Link
      href={href}
      className="flex h-full flex-col rounded-xl border border-border bg-surface p-5 transition-colors hover:border-border/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border"
    >
      <span className="mb-4 flex h-9 w-9 items-center justify-center rounded-md bg-surface text-ink">
        {icon}
      </span>
      <span className="font-editorial text-lg font-semibold text-ink">{label}</span>
      <span className="mt-1 flex-1 text-sm leading-relaxed text-muted">{description}</span>
      {count ? <span className="mt-3 text-xs font-medium text-ink">{count}</span> : null}
    </Link>
  );
}
