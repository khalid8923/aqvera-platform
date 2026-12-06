"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { StartConversationButton } from "@/components/StartConversationButton";
import { Button } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { CardSkeletonGrid, ListSkeleton, Skeleton } from "@/components/Skeleton";
import { EmptyState } from "@/components/EmptyState";
import { SectionCard } from "@/components/SectionCard";
import { CourseFormDialog } from "@/components/CourseFormDialog";
import { useAuth } from "@/components/AuthContext";
import { FEATURED_SECTIONS, ACADEMIC_SECTIONS, getSectionByDomain } from "@/lib/sections";
import { formatRelativeTime } from "@/lib/format";
import type { Conversation, Course } from "@/lib/types";
import {
  ArrowRightIcon,
  BookIcon,
  CardsIcon,
  ChartIcon,
  ClipboardIcon,
  FolderIcon,
  MessageIcon,
  NotebookIcon,
  PlusIcon,
} from "@/components/Icons";

const STUDY_TOOLS = [
  { href: "/notes", label: "Notes", description: "Capture ideas and coursework", icon: NotebookIcon },
  { href: "/flashcards", label: "Flashcards", description: "Review with spaced repetition", icon: CardsIcon },
  { href: "/assessments", label: "Assessments", description: "Practice and check understanding", icon: ClipboardIcon },
  { href: "/progress", label: "Progress", description: "See evidence-based mastery", icon: ChartIcon },
];

export default function DashboardPage() {
  const { apiFetch, user, isAuthenticated, isLoading } = useAuth();
  const [courses, setCourses] = useState<Course[]>([]);
  const [recentChats, setRecentChats] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [conversationError, setConversationError] = useState("");

  const loadDashboard = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const [courseRes, chatRes] = await Promise.all([
        apiFetch("/api/courses"),
        apiFetch("/api/conversations?limit=5"),
      ]);

      if (!courseRes.ok) throw new Error("We could not load your courses.");
      const courseData = (await courseRes.json()) as Course[];
      setCourses(courseData);

      if (chatRes.ok) {
        setRecentChats((await chatRes.json()) as Conversation[]);
      }
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "We could not load your dashboard.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        setLoading(true);
        setError(null);
        const [courseRes, chatRes] = await Promise.all([
          apiFetch("/api/courses"),
          apiFetch("/api/conversations?limit=5"),
        ]);

        if (!courseRes.ok) throw new Error("We could not load your courses.");
        const courseData = (await courseRes.json()) as Course[];
        if (cancelled) return;
        setCourses(courseData);

        if (chatRes.ok) {
          const chatData = (await chatRes.json()) as Conversation[];
          if (!cancelled) setRecentChats(chatData);
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error ? loadError.message : "We could not load your dashboard."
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
        <PageContainer>
          <div className="mb-8 space-y-3 border-b border-border pb-6">
            <Skeleton className="h-4 w-24" />
            <Skeleton className="h-10 w-72" />
            <Skeleton className="h-4 w-96 max-w-full" />
          </div>
          <CardSkeletonGrid count={3} />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="Sign in to access your courses, conversations, and study tools." />
      </Shell>
    );
  }

  const firstName = user?.full_name?.trim().split(" ")[0];
  const activeCourses = courses.filter((course) => !course.is_archived);
  const continueCourses = [...activeCourses]
    .sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime())
    .slice(0, 3);
  const courseById = new Map(courses.map((course) => [course.id, course]));

  return (
    <Shell>
      <PageContainer>
        <PageHeader
          eyebrow="Workspace"
          title={firstName ? `Welcome back, ${firstName}` : "Welcome back"}
          description="Pick up where you left off, or start a focused study session with your materials."
          actions={
            <>
              <StartConversationButton onError={setConversationError} />
              <Button onClick={() => setFormOpen(true)}>
                <PlusIcon size={17} />
                Create course
              </Button>
            </>
          }
        />

        {error ? (
          <Alert tone="error" title="Dashboard unavailable" className="mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => void loadDashboard()}
                className="font-semibold underline underline-offset-4 hover:text-ink"
              >
                Try again
              </button>
            </div>
          </Alert>
        ) : null}

        {conversationError ? (
          <Alert tone="error" className="mb-6">
            {conversationError}
          </Alert>
        ) : null}

        <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_20rem]">
          <div className="min-w-0 space-y-10">
            <section aria-labelledby="continue-heading">
              <div className="mb-5 flex items-end justify-between gap-4">
                <div>
                  <h2 id="continue-heading" className="font-editorial text-2xl font-semibold text-ink">
                    Continue learning
                  </h2>
                  <p className="mt-1 text-sm text-muted">
                    Your most recently active courses.
                  </p>
                </div>
                <Link
                  href="/courses"
                  className="shrink-0 text-sm font-medium text-ink underline-offset-4 hover:text-ink hover:underline"
                >
                  All courses
                </Link>
              </div>

              {loading ? (
                <CardSkeletonGrid count={3} />
              ) : continueCourses.length === 0 ? (
                <EmptyState
                  icon={<BookIcon size={22} />}
                  title="No active courses yet"
                  description="Create a course to organize your materials and begin studying."
                  action={
                    <Button onClick={() => setFormOpen(true)}>
                      <PlusIcon size={17} />
                      Create your first course
                    </Button>
                  }
                />
              ) : (
                <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
                  {continueCourses.map((course) => (
                    <Link
                      key={course.id}
                      href={`/courses/${course.id}`}
                      className="group flex h-full flex-col rounded-xl border border-border bg-white p-5 transition-colors hover:border-border/40"
                    >
                      <div className="mb-4 flex items-start justify-between gap-3">
                        <span className="flex h-9 w-9 items-center justify-center rounded-md bg-white text-ink">
                          <BookIcon size={18} />
                        </span>
                        <span className="text-xs text-muted">
                          {formatRelativeTime(course.updated_at)}
                        </span>
                      </div>
                      <h3 className="font-editorial text-lg font-semibold leading-snug text-ink">
                        {course.title}
                      </h3>
                      <p className="mt-1 text-xs text-muted">
                        {getSectionByDomain(course.subject_domain ?? "")?.label ||
                          course.subject_domain ||
                          "General"}
                        {course.course_code ? ` · ${course.course_code}` : ""}
                      </p>
                      <span className="mt-auto flex items-center gap-1 pt-5 text-xs font-semibold text-ink">
                        Open course
                        <ArrowRightIcon
                          size={14}
                          className="transition-transform group-hover:translate-x-0.5 motion-reduce:transition-none"
                        />
                      </span>
                    </Link>
                  ))}
                </div>
              )}
            </section>

            <section aria-labelledby="conversations-heading">
              <div className="mb-5 flex items-end justify-between gap-4">
                <div>
                  <h2 id="conversations-heading" className="font-editorial text-2xl font-semibold text-ink">
                    Recent conversations
                  </h2>
                  <p className="mt-1 text-sm text-muted">
                    Continue a discussion with your AI study companion.
                  </p>
                </div>
              </div>

              {loading ? (
                <ListSkeleton count={3} />
              ) : recentChats.length === 0 ? (
                <EmptyState
                  icon={<MessageIcon size={22} />}
                  title="No conversations yet"
                  description="Ask about a concept, work through a problem, or review a topic from your course."
                  action={<StartConversationButton label="Start a conversation" />}
                />
              ) : (
                <ul className="divide-y divide-border overflow-hidden rounded-xl border border-border bg-white">
                  {recentChats.map((chat) => {
                    const course = chat.course_id ? courseById.get(chat.course_id) : undefined;
                    return (
                      <li key={chat.id}>
                        <Link
                          href={`/chat/${chat.id}`}
                          className="group flex items-center gap-4 px-5 py-4 transition-colors hover:bg-surface/60"
                        >
                          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-white text-ink">
                            <MessageIcon size={18} />
                          </span>
                          <span className="min-w-0 flex-1">
                            <span className="block truncate text-sm font-medium text-ink">
                              {chat.title}
                            </span>
                            <span className="mt-0.5 block text-xs text-muted">
                              {course ? `${course.title} · ` : ""}
                              {formatRelativeTime(chat.updated_at)}
                            </span>
                          </span>
                          <ArrowRightIcon
                            size={16}
                            className="shrink-0 text-muted transition-transform group-hover:translate-x-0.5 motion-reduce:transition-none"
                          />
                        </Link>
                      </li>
                    );
                  })}
                </ul>
              )}
            </section>
          </div>

          <aside className="space-y-6 lg:pt-1">
            <div className="rounded-xl border border-border bg-white p-5">
              <h2 className="font-editorial text-lg font-semibold text-ink">Quick actions</h2>
              <div className="mt-4 space-y-1">
                <div>
                  <StartConversationButton
                    variant="ghost"
                    size="sm"
                    fullWidth
                    className="justify-start"
                    label="New conversation"
                    onError={setConversationError}
                  />
                </div>
                <button
                  type="button"
                  onClick={() => setFormOpen(true)}
                  className="flex w-full items-center gap-3 rounded-md px-2.5 py-2 text-left text-sm text-muted transition-colors hover:bg-surface hover:text-ink"
                >
                  <PlusIcon size={17} className="text-ink" />
                  Create a course
                </button>
                <Link
                  href="/resources"
                  className="flex items-center gap-3 rounded-md px-2.5 py-2 text-sm text-muted transition-colors hover:bg-surface hover:text-ink"
                >
                  <FolderIcon size={17} className="text-ink" />
                  Upload study material
                </Link>
              </div>
            </div>

            <div className="rounded-xl border border-border bg-white p-5">
              <h2 className="font-editorial text-lg font-semibold text-ink">Study toolkit</h2>
              <ul className="mt-4 space-y-1">
                {STUDY_TOOLS.map((tool) => {
                  const Icon = tool.icon;
                  return (
                    <li key={tool.href}>
                      <Link
                        href={tool.href}
                        className="group flex items-start gap-3 rounded-md px-2.5 py-2 transition-colors hover:bg-surface"
                      >
                        <Icon size={17} className="mt-0.5 shrink-0 text-ink" />
                        <span className="min-w-0">
                          <span className="block text-sm font-medium text-ink">{tool.label}</span>
                          <span className="block text-xs leading-relaxed text-muted">
                            {tool.description}
                          </span>
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>

            <div className="rounded-xl border border-blue/25 bg-blue-light/15 p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.12em] text-ink">
                Academic library
              </p>
              <p className="mt-2 text-sm leading-relaxed text-ink">
                Browse {ACADEMIC_SECTIONS.length} academic sections and find the right home for
                each course.
              </p>
              <Link
                href="/sections"
                className="mt-3 inline-flex items-center gap-1 text-sm font-semibold text-ink hover:text-ink"
              >
                Explore sections
                <ArrowRightIcon size={15} />
              </Link>
            </div>
          </aside>
        </div>

        <section aria-labelledby="sections-heading" className="mt-12 border-t border-border pt-10">
          <div className="mb-5 flex items-end justify-between gap-4">
            <div>
              <h2 id="sections-heading" className="font-editorial text-2xl font-semibold text-ink">
                Academic sections
              </h2>
              <p className="mt-1 text-sm text-muted">
                Start from a discipline, then add courses and materials.
              </p>
            </div>
            <Link
              href="/sections"
              className="shrink-0 text-sm font-medium text-ink underline-offset-4 hover:text-ink hover:underline"
            >
              View all
            </Link>
          </div>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
            {FEATURED_SECTIONS.map((section) => (
              <SectionCard key={section.id} section={section} />
            ))}
          </div>
        </section>
      </PageContainer>

      {formOpen ? (
        <CourseFormDialog
          onClose={() => setFormOpen(false)}
          onSaved={(course) => setCourses((current) => [course, ...current])}
        />
      ) : null}
    </Shell>
  );
}
