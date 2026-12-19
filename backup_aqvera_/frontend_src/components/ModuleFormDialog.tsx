"use client";

import { useState } from "react";
import { useAuth } from "@/components/AuthContext";
import { Dialog } from "@/components/Dialog";
import { Button } from "@/components/Button";
import { Field, inputClasses } from "@/components/Field";
import { Alert } from "@/components/Alert";
import type { Module } from "@/lib/types";

export function ModuleFormDialog({
  courseId,
  initial,
  onClose,
  onSaved,
}: {
  courseId: number;
  initial?: Module | null;
  onClose: () => void;
  onSaved: (module: Module) => void;
}) {
  const { apiFetch } = useAuth();
  const [title, setTitle] = useState(initial?.title ?? "");
  const [description, setDescription] = useState(initial?.description ?? "");
  const [orderIndex, setOrderIndex] = useState(initial?.order_index ?? 0);
  const [estimatedHours, setEstimatedHours] = useState(
    initial && initial.estimated_hours != null
      ? String(initial.estimated_hours)
      : ""
  );
  const [titleError, setTitleError] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const isEditing = Boolean(initial);
  const moduleId = initial?.id;

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      setTitleError("Enter a module title.");
      return;
    }
    setTitleError("");
    setError("");
    setSubmitting(true);

    const payload: Record<string, unknown> = {
      title: trimmedTitle,
      description: description || undefined,
      order_index: Number(orderIndex) || 0,
      estimated_hours: estimatedHours.trim() !== "" ? Number(estimatedHours) : null,
    };

    const url = isEditing && moduleId
      ? `/api/courses/${courseId}/modules/${moduleId}`
      : `/api/courses/${courseId}/modules`;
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
            : `Could not ${isEditing ? "save" : "create"} the module.`
        );
      }
      const moduleData = (await res.json()) as Module;
      onSaved(moduleData);
      onClose();
    } catch (submitError) {
      setError(
        submitError instanceof Error ? submitError.message : `Could not ${isEditing ? "save" : "create"} the module.`
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog
      open
      onClose={onClose}
      title={isEditing ? "Edit module" : "Add module"}
      description={isEditing ? "Update the module title and description." : "Add a module to organize topics and lessons for this course."}
      size="md"
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-5">
        {error ? <Alert tone="error">{error}</Alert> : null}

        <Field id="module-title" label="Module title" required error={titleError}>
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
              placeholder="e.g. Module 1: Foundations"
              autoComplete="off"
            />
          )}
        </Field>

        <Field id="module-description" label="Module description">
          {(props) => (
            <textarea
              {...props}
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={4}
              className={inputClasses}
              placeholder="Briefly describe what this module covers."
            />
          )}
        </Field>

        <div className="grid gap-4 sm:grid-cols-3">
          <Field id="module-order" label="Order" hint="Position within the course.">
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
          <Field id="module-hours" label="Estimated hours" hint="Optional.">
            {(props) => (
              <input
                {...props}
                type="number"
                value={estimatedHours}
                onChange={(event) => setEstimatedHours(event.target.value)}
                className={inputClasses}
                min="0"
                step="0.5"
              />
            )}
          </Field>
        </div>

        <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
          <Button type="button" variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            {isEditing ? "Save module" : "Add module"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}