"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Alert } from "@/components/Alert";
import { Badge } from "@/components/Badge";
import { Button, LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Skeleton } from "@/components/Skeleton";
import { Dialog } from "@/components/Dialog";
import { Field, inputClasses } from "@/components/Field";
import { useAuth } from "@/components/AuthContext";
import { getSectionByDomain } from "@/lib/sections";
import { formatRelativeTime } from "@/lib/format";
import type { Conversation, Course, Topic } from "@/lib/types";
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  BookIcon,
  MessageIcon,
  NotebookIcon,
  PlusIcon,
} from "@/components/Icons";

export default function CourseWorkspacePage() {
  const params = useParams();
  const router = useRouter();
  const courseId = Number(typeof params.id === "string" ? params.id : "");
  const validId = Number.isInteger(courseId) && courseId > 0;
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [course, setCourse] = useState<Course | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [loading, setLoading] = useState(validId);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [titleError, setTitleError] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState("");

  const load = useCallback(async () => {
    if (!validId) return;
    try {
      const courseRes = await apiFetch(`/api/courses/${courseId}`);
      if (!courseRes.ok) {
        throw new Error(
          courseRes.status === 404
            ? "This course could not be found. It may have been deleted."
            : "We could not load this course."
        );
      }
      const courseData = (await courseRes.json()) as Course;
      setCourse(courseData);
      setNewTitle(`Study session — ${courseData.title}`);

      const [conversationsRes, topicsRes] = await Promise.all([
        apiFetch(`/api/conversations?course_id=${courseId}`),
        apiFetch(`/api/study/courses/${courseId}/topics`),
      ]);
      setConversations(conversationsRes.ok ? ((await conversationsRes.json()) as Conversation[]) : []);
      setTopics(topicsRes.ok ? ((await topicsRes.json()) as Topic[]) : []);
      setError("");
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "We could not load this course.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch, courseId, validId]);

  useEffect(() => {
    if (!isAuthenticated || !validId) return;
    let cancelled = false;
    void (async () => {
      try {
        const courseRes = await apiFetch(`/api/courses/${courseId}`);
        if (!courseRes.ok) {
          throw new Error(
            courseRes.status === 404
              ? "This course could not be found. It may have been deleted."
              : "We could not load this course."
          );
        }
        const courseData = (await courseRes.json()) as Course;
        if (cancelled) return;
        setCourse(courseData);
        setNewTitle(`Study session — ${courseData.title}`);

        const [conversationsRes, topicsRes] = await Promise.all([
          apiFetch(`/api/conversations?course_id=${courseId}`),
          apiFetch(`/api/study/courses/${courseId}/topics`),
        ]);
        if (cancelled) return;
        setConversations(
          conversationsRes.ok ? ((await conversationsRes.json()) as Conversation[]) : []
        );
        setTopics(topicsRes.ok ? ((await topicsRes.json()) as Topic[]) : []);
        setError("");
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error ? loadError.message : "We could not load this course."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, courseId, isAuthenticated, validId]);

  function retryLoad() {
    setLoading(true);
    void load();
  }

  async function handleCreateConversation(event: React.FormEvent) {
    event.preventDefault();
    if (!course) return;
    const title = newTitle.trim();
    if (!title) {
      setTitleError("Enter a title for the conversation.");
      return;
    }
    setCreating(true);
    setTitleError("");
    setCreateError("");
    try {
      const res = await apiFetch("/api/conversations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, course_id: course.id }),
      });
      if (!res.ok) throw new Error("We could not start the conversation.");
      const conversation = (await res.json()) as Conversation;
      setModalOpen(false);
      router.push(`/chat/${conversation.id}`);
    } catch (createFailure) {
      setCreateError(
        createFailure instanceof Error
          ? createFailure.message
          : "We could not start the conversation."
      );
    } finally {
      setCreating(false);
    }
  }

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="5xl">
          <Skeleton className="mb-8 h-32 w-full rounded-xl" />
          <div className="grid gap-5 sm:grid-cols-2">
            <Skeleton className="h-48 rounded-xl" />
            <Skeleton className="h-48 rounded-xl" />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="Sign in to open this course workspace, its lessons, and its conversations." />
      </Shell>
    );
  }

  if (!validId) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <EmptyState
            icon={<BookIcon size={22} />}
            title="Course address not valid"
            description="The course address in this link is not valid. Open the course from your library instead."
            action={
              <LinkButton href="/courses" variant="secondary">
                Back to course library
              </LinkButton>
            }
          />
        </PageContainer>
      </Shell>
    );
  }

  if (loading) {
    return (
      <Shell>
        <PageContainer width="5xl">
          <Skeleton className="mb-8 h-32 w-full rounded-xl" />
          <div className="grid gap-5 sm:grid-cols-2">
            <Skeleton className="h-48 rounded-xl" />
            <Skeleton className="h-48 rounded-xl" />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (error || !course) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <EmptyState
            icon={<BookIcon size={22} />}
            title="Course unavailable"
            description={error || "This course could not be found."}
            action={
              <>
                <Button variant="secondary" onClick={retryLoad}>
                  Try again
                </Button>
                <LinkButton href="/courses" variant="secondary">
                  Back to course library
                </LinkButton>
              </>
            }
          />
        </PageContainer>
      </Shell>
    );
  }

  const section = getSectionByDomain(course.subject_domain ?? "");

  return (
    <Shell>
      <PageContainer width="5xl">
        <div className="mb-5">
          <Link
            href="/courses"
            className="inline-flex items-center gap-1.5 text-sm text-muted transition-colors hover:text-ink"
          >
            <ArrowLeftIcon size={15} />
            Course library
          </Link>
        </div>

        <PageHeader
          eyebrow={section?.label ?? "Course workspace"}
          title={course.title}
          description={course.description || "No course description has been added yet."}
          meta={
            <div className="flex flex-wrap items-center gap-2 text-sm text-muted">
              <span>
                {[
                  course.course_code,
                  course.university,
                  course.department,
                  course.semester,
                ]
                  .filter(Boolean)
                  .join(" · ") || "No course details yet"}
              </span>
              {course.is_archived ? <Badge tone="warm">Archived</Badge> : null}
            </div>
          }
          actions={
            <>
              <LinkButton href="/notes" variant="secondary">
                <NotebookIcon size={16} />
                Notes
              </LinkButton>
              <Button onClick={() => setModalOpen(true)}>
                <PlusIcon size={17} />
                New conversation
              </Button>
            </>
          }
        />

        <section aria-labelledby="course-details-heading" className="rounded-xl border border-border bg-white p-6">
          <h2
            id="course-details-heading"
            className="text-xs font-semibold uppercase tracking-[0.14em] text-muted"
          >
            Course details
          </h2>
          <dl className="mt-4 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: "University", value: course.university },
              { label: "Department", value: course.department },
              { label: "Semester", value: course.semester },
              { label: "Content language", value: course.primary_language === "ar" ? "Arabic" : course.primary_language === "en" ? "English" : course.primary_language },
            ].map((item) => (
              <div key={item.label}>
                <dt className="text-xs text-muted">{item.label}</dt>
                <dd className="mt-1 text-sm font-medium text-ink">{item.value || "Not set"}</dd>
              </div>
            ))}
          </dl>
        </section>

        <div className="mt-8 grid gap-8 lg:grid-cols-[1.15fr_1fr]">
          <section aria-labelledby="lessons-heading">
            <div className="mb-3 flex items-end justify-between gap-3">
              <div>
                <h2 id="lessons-heading" className="font-editorial text-2xl font-semibold text-ink">
                  Lessons and topics
                </h2>
                <p className="mt-1 text-sm text-muted">
                  The structure recorded for this course.
                </p>
              </div>
              <span className="text-xs text-muted">{topics.length}</span>
            </div>

            {topics.length === 0 ? (
              <div className="rounded-xl border border-border bg-white px-5 py-8 text-center">
                <p className="text-sm font-medium text-ink">No lessons recorded yet</p>
                <p className="mx-auto mt-1 max-w-sm text-sm leading-relaxed text-muted">
                  Lessons and topics appear here once they are created for this course.
                </p>
              </div>
            ) : (
              <ol className="space-y-2.5">
                {topics.map((topic, index) => (
                  <li
                    key={topic.id}
                    className="flex items-start gap-3 rounded-xl border border-border bg-white px-5 py-4"
                  >
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-white text-ink">
                      {index + 1}
                    </span>
                    <span className="min-w-0">
                      <span className="block text-sm font-medium text-ink">{topic.title}</span>
                      {topic.description ? (
                        <span className="mt-0.5 block text-sm leading-relaxed text-muted">
                          {topic.description}
                        </span>
                      ) : null}
                    </span>
                  </li>
                ))}
              </ol>
            )}
          </section>

          <section aria-labelledby="conversations-heading">
            <div className="mb-3 flex items-end justify-between gap-3">
              <div>
                <h2
                  id="conversations-heading"
                  className="font-editorial text-2xl font-semibold text-ink"
                >
                  Conversations
                </h2>
                <p className="mt-1 text-sm text-muted">Study discussions tied to this course.</p>
              </div>
              <span className="text-xs text-muted">{conversations.length}</span>
            </div>

            {conversations.length === 0 ? (
              <div className="rounded-xl border border-border bg-white px-5 py-8 text-center">
                <span className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-md bg-white text-ink">
                  <MessageIcon size={19} />
                </span>
                <p className="text-sm font-medium text-ink">No conversations yet</p>
                <p className="mx-auto mt-1 max-w-sm text-sm leading-relaxed text-muted">
                  Start a conversation to ask about this course. AI answers depend on a configured
                  provider.
                </p>
                <Button className="mt-4" size="sm" onClick={() => setModalOpen(true)}>
                  <PlusIcon size={16} />
                  New conversation
                </Button>
              </div>
            ) : (
              <ul className="divide-y divide-border overflow-hidden rounded-xl border border-border bg-white">
                {conversations.map((conversation) => (
                  <li key={conversation.id}>
                    <Link
                      href={`/chat/${conversation.id}`}
                      className="flex items-center justify-between gap-3 px-5 py-4 transition-colors hover:bg-white/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-navy"
                    >
                      <span className="min-w-0">
                        <span className="block truncate text-sm font-medium text-ink">
                          {conversation.title}
                        </span>
                        <span className="mt-0.5 block text-xs text-muted">
                          Updated {formatRelativeTime(conversation.updated_at)}
                        </span>
                      </span>
                      <ArrowRightIcon size={16} className="shrink-0 text-muted" />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>

        {createError ? (
          <Alert tone="error" className="mt-6">
            {createError}
          </Alert>
        ) : null}
      </PageContainer>

      <Dialog
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="New conversation"
        description={`Start a study conversation for ${course.title}.`}
        size="md"
      >
        <form onSubmit={handleCreateConversation} className="space-y-5" noValidate>
          {createError ? <Alert tone="error">{createError}</Alert> : null}
          <Field id="conversation-title" label="Conversation title" required error={titleError}>
            {(props) => (
              <input
                {...props}
                data-autofocus
                value={newTitle}
                onChange={(event) => {
                  setNewTitle(event.target.value);
                  if (titleError) setTitleError("");
                }}
                className={inputClasses}
                autoComplete="off"
              />
            )}
          </Field>
          <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setModalOpen(false)}
              disabled={creating}
            >
              Cancel
            </Button>
            <Button type="submit" loading={creating}>
              Start conversation
            </Button>
          </div>
        </form>
      </Dialog>
    </Shell>
  );
}
