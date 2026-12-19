"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Alert } from "@/components/Alert";
import { EmptyState } from "@/components/EmptyState";
import { ListSkeleton } from "@/components/Skeleton";
import { Dialog } from "@/components/Dialog";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { Field, inputClasses } from "@/components/Field";
import { useAuth } from "@/components/AuthContext";
import { formatRelativeTime } from "@/lib/format";
import type { Note } from "@/lib/types";
import {
  CheckCircleIcon,
  NotebookIcon,
  PinIcon,
  PlusIcon,
  SearchIcon,
  TrashIcon,
} from "@/components/Icons";

export default function NotesPage() {
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [notes, setNotes] = useState<Note[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newContent, setNewContent] = useState("");
  const [newTitleError, setNewTitleError] = useState("");
  const [creating, setCreating] = useState(false);
  const [editing, setEditing] = useState<Note | null>(null);
  const [draftTitle, setDraftTitle] = useState("");
  const [draftContent, setDraftContent] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [saved, setSaved] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<Note | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadNotes = useCallback(async () => {
    try {
      const res = await apiFetch("/api/study/notes");
      if (!res.ok) throw new Error("We could not load your notes.");
      setNotes((await res.json()) as Note[]);
      setError("");
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "We could not load your notes.");
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch("/api/study/notes");
        if (!res.ok) throw new Error("We could not load your notes.");
        const data = (await res.json()) as Note[];
        if (!cancelled) {
          setNotes(data);
          setError("");
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error ? loadError.message : "We could not load your notes."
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
    void loadNotes();
  }

  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return notes;
    return notes.filter(
      (note) =>
        note.title.toLowerCase().includes(query) || note.content.toLowerCase().includes(query)
    );
  }, [notes, search]);

  const pinned = filtered.filter((note) => note.is_pinned);
  const regular = filtered.filter((note) => !note.is_pinned);

  function openEditor(note: Note) {
    setEditing(note);
    setDraftTitle(note.title);
    setDraftContent(note.content);
    setSaveError("");
    setSaved(false);
  }

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    const title = newTitle.trim();
    if (!title) {
      setNewTitleError("Enter a title for the note.");
      return;
    }
    setCreating(true);
    setNewTitleError("");
    try {
      const res = await apiFetch("/api/study/notes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, content: newContent.trim() }),
      });
      if (!res.ok) throw new Error("We could not create the note.");
      const note = (await res.json()) as Note;
      setNotes((current) => [note, ...current]);
      setCreateOpen(false);
      setNewTitle("");
      setNewContent("");
      openEditor(note);
    } catch (createError) {
      setNewTitleError(
        createError instanceof Error ? createError.message : "We could not create the note."
      );
    } finally {
      setCreating(false);
    }
  }

  async function handleSave(event?: React.FormEvent) {
    event?.preventDefault();
    if (!editing || saving) return;
    const title = draftTitle.trim();
    if (!title) {
      setSaveError("A note needs a title.");
      return;
    }
    setSaving(true);
    setSaveError("");
    setSaved(false);
    try {
      const res = await apiFetch(`/api/study/notes/${editing.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, content: draftContent }),
      });
      if (!res.ok) throw new Error("We could not save your changes.");
      const updated = (await res.json()) as Note;
      setEditing(updated);
      setNotes((current) => current.map((note) => (note.id === updated.id ? updated : note)));
      setSaved(true);
    } catch (saveFailure) {
      setSaveError(
        saveFailure instanceof Error ? saveFailure.message : "We could not save your changes."
      );
    } finally {
      setSaving(false);
    }
  }

  async function togglePin(note: Note) {
    try {
      const res = await apiFetch(`/api/study/notes/${note.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_pinned: !note.is_pinned }),
      });
      if (!res.ok) throw new Error("We could not update the note.");
      const updated = (await res.json()) as Note;
      setNotes((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      if (editing?.id === updated.id) setEditing(updated);
    } catch (pinError) {
      setSaveError(pinError instanceof Error ? pinError.message : "We could not update the note.");
    }
  }

  async function handleDelete() {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      const res = await apiFetch(`/api/study/notes/${deleteTarget.id}`, { method: "DELETE" });
      if (!res.ok) throw new Error("We could not delete the note.");
      setNotes((current) => current.filter((note) => note.id !== deleteTarget.id));
      if (editing?.id === deleteTarget.id) setEditing(null);
      setDeleteTarget(null);
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "We could not delete the note.");
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  }

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="5xl">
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
      <PageContainer width="5xl">
        <PageHeader
          eyebrow="Study"
          title="Notes"
          description="Your personal knowledge base. Write notes for a course, pin the important ones, and search them when you need them."
          meta={
            !loading ? (
              <p className="text-sm text-muted">
                {notes.length} {notes.length === 1 ? "note" : "notes"}
                {pinned.length > 0 ? ` · ${pinned.length} pinned` : ""}
              </p>
            ) : null
          }
          actions={
            <Button onClick={() => setCreateOpen(true)}>
              <PlusIcon size={17} />
              New note
            </Button>
          }
        />

        {error ? (
          <Alert tone="error" title="Notes unavailable" className="mb-6">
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

        <div className="mb-6 max-w-md">
          <Field id="notes-search" label="Search notes">
            {(props) => (
              <div className="relative">
                <SearchIcon
                  size={17}
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
                />
                <input
                  {...props}
                  type="search"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  className={`${inputClasses} pl-9`}
                  placeholder="Search titles and content"
                />
              </div>
            )}
          </Field>
        </div>

        {loading ? (
          <ListSkeleton count={4} />
        ) : notes.length === 0 ? (
          <EmptyState
            icon={<NotebookIcon size={22} />}
            title="No notes yet"
            description="Create your first note to capture an idea, summarize a reading, or plan a study session."
            action={
              <Button onClick={() => setCreateOpen(true)}>
                <PlusIcon size={17} />
                Create your first note
              </Button>
            }
          />
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={<SearchIcon size={22} />}
            title="No notes match your search"
            description={`Nothing matched “${search.trim()}”. Try a different word or clear the search.`}
            action={
              <Button variant="secondary" onClick={() => setSearch("")}>
                Clear search
              </Button>
            }
          />
        ) : (
          <div className="space-y-8">
            {pinned.length > 0 ? (
              <section aria-labelledby="pinned-notes-heading">
                <h2
                  id="pinned-notes-heading"
                  className="mb-3 text-xs font-semibold uppercase tracking-[0.14em] text-muted"
                >
                  Pinned
                </h2>
                <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {pinned.map((note) => (
                    <NoteCard
                      key={note.id}
                      note={note}
                      onOpen={() => openEditor(note)}
                      onDelete={() => setDeleteTarget(note)}
                      onTogglePin={() => void togglePin(note)}
                    />
                  ))}
                </ul>
              </section>
            ) : null}

            <section aria-labelledby="all-notes-heading">
              <h2
                id="all-notes-heading"
                className="mb-3 text-xs font-semibold uppercase tracking-[0.14em] text-muted"
              >
                {pinned.length > 0 ? "Other notes" : "All notes"}
              </h2>
              {regular.length === 0 ? (
                <p className="rounded-xl border border-border bg-surface px-5 py-6 text-sm text-muted">
                  Every note is pinned. Unpin a note to move it here.
                </p>
              ) : (
                <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {regular.map((note) => (
                    <NoteCard
                      key={note.id}
                      note={note}
                      onOpen={() => openEditor(note)}
                      onDelete={() => setDeleteTarget(note)}
                      onTogglePin={() => void togglePin(note)}
                    />
                  ))}
                </ul>
              )}
            </section>
          </div>
        )}
      </PageContainer>

      <Dialog
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="New note"
        description="Give the note a title. You can add more detail after it is created."
        size="md"
      >
        <form onSubmit={handleCreate} noValidate className="space-y-5">
          <Field id="new-note-title" label="Title" required error={newTitleError}>
            {(props) => (
              <input
                {...props}
                data-autofocus
                value={newTitle}
                onChange={(event) => {
                  setNewTitle(event.target.value);
                  if (newTitleError) setNewTitleError("");
                }}
                className={inputClasses}
                placeholder="e.g. Summary of chapter 3"
                autoComplete="off"
              />
            )}
          </Field>
          <Field id="new-note-content" label="Content" hint="Optional — you can edit this later.">
            {(props) => (
              <textarea
                {...props}
                value={newContent}
                onChange={(event) => setNewContent(event.target.value)}
                rows={5}
                className={inputClasses}
                placeholder="Write your note…"
              />
            )}
          </Field>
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
              Create note
            </Button>
          </div>
        </form>
      </Dialog>

      <Dialog
        open={Boolean(editing)}
        onClose={() => setEditing(null)}
        title="Edit note"
        description={editing ? `Last updated ${formatRelativeTime(editing.updated_at)}` : undefined}
        size="lg"
      >
        {editing ? (
          <form onSubmit={handleSave} className="space-y-5">
            {saveError ? <Alert tone="error">{saveError}</Alert> : null}
            {saved ? (
              <p className="flex items-center gap-2 text-sm font-medium text-ink" role="status">
                <CheckCircleIcon size={16} />
                Changes saved
              </p>
            ) : null}

            <Field id="note-title" label="Title" required>
              {(props) => (
                <input
                  {...props}
                  value={draftTitle}
                  onChange={(event) => {
                    setDraftTitle(event.target.value);
                    setSaved(false);
                  }}
                  className={inputClasses}
                />
              )}
            </Field>

            <Field id="note-content" label="Content">
              {(props) => (
                <textarea
                  {...props}
                  value={draftContent}
                  onChange={(event) => {
                    setDraftContent(event.target.value);
                    setSaved(false);
                  }}
                  rows={14}
                  className={`${inputClasses} font-mono text-[13px] leading-relaxed`}
                  placeholder="Write your note…"
                />
              )}
            </Field>

            <div className="flex flex-col gap-3 border-t border-border pt-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => void togglePin(editing)}
                >
                  <PinIcon size={15} />
                  {editing.is_pinned ? "Unpin note" : "Pin note"}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setDeleteTarget(editing)}
                >
                  <TrashIcon size={15} />
                  Delete note
                </Button>
              </div>
              <div className="flex flex-col-reverse gap-2 sm:flex-row">
                <Button type="button" variant="secondary" onClick={() => setEditing(null)}>
                  Close
                </Button>
                <Button type="submit" loading={saving}>
                  Save changes
                </Button>
              </div>
            </div>
          </form>
        ) : null}
      </Dialog>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={() => void handleDelete()}
        title="Delete note"
        description={
          deleteTarget
            ? `“${deleteTarget.title}” will be deleted. This cannot be undone.`
            : "This note will be deleted. This cannot be undone."
        }
        confirmLabel="Delete note"
        loading={deleting}
      />
    </Shell>
  );
}

function NoteCard({
  note,
  onOpen,
  onDelete,
  onTogglePin,
}: {
  note: Note;
  onOpen: () => void;
  onDelete: () => void;
  onTogglePin: () => void;
}) {
  return (
    <li
      className={`relative flex h-full flex-col rounded-xl border p-5 transition-colors ${
        note.is_pinned
          ? "border-border/25 bg-surface"
          : "border-border bg-surface hover:border-border/40"
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <h3 className="min-w-0 font-editorial text-lg font-semibold leading-snug text-ink">
          <button
            type="button"
            onClick={onOpen}
            className="text-left after:absolute after:inset-0 after:rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
          >
            {note.title}
          </button>
        </h3>
        <div className="relative z-10 flex shrink-0 items-center gap-1">
          {note.is_pinned ? <Badge tone="neutral">Pinned</Badge> : null}
          <button
            type="button"
            onClick={onTogglePin}
            aria-label={note.is_pinned ? `Unpin ${note.title}` : `Pin ${note.title}`}
            aria-pressed={note.is_pinned}
            className="flex h-8 w-8 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-border"
          >
            <PinIcon size={15} />
          </button>
          <button
            type="button"
            onClick={onDelete}
            aria-label={`Delete ${note.title}`}
            className="flex h-8 w-8 items-center justify-center rounded-md text-muted transition-colors hover:bg-orange-fill-hover/15 hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
          >
            <TrashIcon size={15} />
          </button>
        </div>
      </div>
      <p className="mt-2 line-clamp-3 flex-1 text-sm leading-relaxed text-muted">
        {note.content.trim() || "No content yet."}
      </p>
      <p className="mt-4 text-xs text-muted">
        Updated {formatRelativeTime(note.updated_at)}
      </p>
    </li>
  );
}
