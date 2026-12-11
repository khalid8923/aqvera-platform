"use client";

import { useState } from "react";
import { useAuth } from "@/components/AuthContext";
import { Dialog } from "@/components/Dialog";
import { Button } from "@/components/Button";
import { Field, inputClasses } from "@/components/Field";
import { Alert } from "@/components/Alert";
import type { Topic } from "@/lib/types";

export function TopicFormDialog({
  courseId,
  onClose,
  onSaved,
}: {
  courseId: number;
  onClose: () => void;
  onSaved: (topic: Topic) => void;
}) {
  const { apiFetch } = useAuth();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [orderIndex, setOrderIndex] = useState(0);
  const [titleError, setTitleError] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      setTitleError("Enter a topic title.");
      return;
    }
    setTitleError("");
    setError("");
    setSubmitting(true);

    const payload = {
      title: trimmedTitle,
      description: description.trim() || undefined,
      order_index: Number(orderIndex) || 0,
    };

    try {
      const res = await apiFetch(`/api/study/courses/${courseId}/topics`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => null);
        throw new Error(
          typeof detail?.detail === "string"
            ? detail.detail
            : "Could not create the topic."
        );
      }
      const topic = (await res.json()) as Topic;
      onSaved(topic);
      onClose();
    } catch (submitError) {
      setError(
        submitError instanceof Error ? submitError.message : "Could not create the topic."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog
      open
      onClose={onClose}
      title="Add topic"
      description="Add a topic to organize lessons in this course."
      size="md"
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-5">
        {error ? <Alert tone="error">{error}</Alert> : null}

        <Field id="topic-title" label="Topic title" required error={titleError}>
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
              placeholder="e.g. Introduction to Calculus"
              autoComplete="off"
            />
          )}
        </Field>

        <Field id="topic-description" label="Description">
          {(props) => (
            <textarea
              {...props}
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={3}
              className={inputClasses}
            />
          )}
        </Field>

        <Field id="topic-order" label="Order" hint="Position of this topic in the syllabus.">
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

        <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
          <Button type="button" variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            Add topic
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
