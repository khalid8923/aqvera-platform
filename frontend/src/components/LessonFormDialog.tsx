"use client";

import { useState } from "react";
import { useAuth } from "@/components/AuthContext";
import { Dialog } from "@/components/Dialog";
import { Button } from "@/components/Button";
import { Field, inputClasses } from "@/components/Field";
import { Alert } from "@/components/Alert";
import type { Lesson } from "@/lib/types";

export function LessonFormDialog({
  courseId,
  topicId,
  initial,
  onClose,
  onSaved,
}: {
  courseId: number;
  topicId?: number;
  initial?: Lesson | null;
  onClose: () => void;
  onSaved: (lesson: Lesson) => void;
}) {
  const { apiFetch } = useAuth();
  const [title, setTitle] = useState(initial?.title ?? "");
  const [content, setContent] = useState(initial?.content ?? "");
  const [contentType, setContentType] = useState(initial?.content_type ?? "text");
  const [orderIndex, setOrderIndex] = useState(initial?.order_index ?? 0);
  const [estimatedMinutes, setEstimatedMinutes] = useState(
    initial && initial.estimated_minutes != null
      ? String(initial.estimated_minutes)
      : ""
  );
  const [isPublished, setIsPublished] = useState(initial?.is_published ?? true);
  const [titleError, setTitleError] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const isEditing = Boolean(initial);
  const lessonId = initial?.id;

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      setTitleError("Enter a lesson title.");
      return;
    }
    setTitleError("");
    setError("");
    setSubmitting(true);

    const payload: Record<string, unknown> = {
      title: trimmedTitle,
      content: content || undefined,
      content_type: contentType,
      order_index: Number(orderIndex) || 0,
      estimated_minutes: estimatedMinutes.trim() !== "" ? Number(estimatedMinutes) : null,
      is_published: isPublished,
    };
    if (topicId) payload.topic_id = topicId;

    const url = isEditing && lessonId
      ? `/api/courses/${courseId}/lessons/${lessonId}`
      : `/api/courses/${courseId}/lessons`;
    const method = isEditing ? "PATCH" : "POST";

    try {
      const res = await apiFetch(url, {
        method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => null);
        throw new Error(
          typeof detail?.detail === "string"
            ? detail.detail
            : `Could not ${isEditing ? "save" : "create"} the lesson.`
        );
      }
      const lesson = (await res.json()) as Lesson;
      onSaved(lesson);
      onClose();
    } catch (submitError) {
      setError(
        submitError instanceof Error ? submitError.message : `Could not ${isEditing ? "save" : "create"} the lesson.`
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog
      open
      onClose={onClose}
      title={isEditing ? "Edit lesson" : "Add lesson"}
      description={isEditing ? "Update the lesson title and content." : "Add a lesson with actual educational content for this topic."}
      size="lg"
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-5">
        {error ? <Alert tone="error">{error}</Alert> : null}

        <Field id="lesson-title" label="Lesson title" required error={titleError}>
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
              placeholder="e.g. Limits and continuity"
              autoComplete="off"
            />
          )}
        </Field>

        <Field id="lesson-content-type" label="Content type">
          {(props) => (
            <select
              {...props}
              value={contentType}
              onChange={(event) => setContentType(event.target.value)}
              className={inputClasses}
            >
              <option value="text">Text</option>
              <option value="markdown">Markdown</option>
            </select>
          )}
        </Field>

        <Field id="lesson-content" label="Lesson content">
          {(props) => (
            <textarea
              {...props}
              value={content}
              onChange={(event) => setContent(event.target.value)}
              rows={12}
              className={inputClasses}
              placeholder="Write the lesson content here. Use headings, fenced code blocks, and blockquotes."
            />
          )}
        </Field>
        <p className="text-xs text-muted">
          Supports headings, fenced code blocks, blockquotes, and paragraphs.
        </p>

        <div className="grid gap-4 sm:grid-cols-3">
          <Field id="lesson-order" label="Order" hint="Position within the topic.">
            {(props) => (
              <input
                {...props}
                type="number"
                value={orderIndex}
                onChange={(event) => setOrderIndex(Number(event.target.value) || 0)}
                className={inputClasses}
                min="0"
              />
            )}
          </Field>
          <Field id="lesson-minutes" label="Estimated minutes" hint="Optional.">
            {(props) => (
              <input
                {...props}
                type="number"
                value={estimatedMinutes}
                onChange={(event) => setEstimatedMinutes(event.target.value)}
                className={inputClasses}
                min="0"
              />
            )}
          </Field>
          <Field id="lesson-published" label="Publish lesson">
            {(props) => (
              <select
                {...props}
                value={isPublished ? "true" : "false"}
                onChange={(event) => setIsPublished(event.target.value === "true")}
                className={inputClasses}
              >
                <option value="true">Published</option>
                <option value="false">Draft</option>
              </select>
            )}
          </Field>
        </div>

        <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
          <Button type="button" variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            {isEditing ? "Save lesson" : "Add lesson"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
