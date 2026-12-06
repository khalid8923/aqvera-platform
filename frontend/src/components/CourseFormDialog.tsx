"use client";

import { useState } from "react";
import { useAuth } from "@/components/AuthContext";
import { Dialog } from "@/components/Dialog";
import { Button } from "@/components/Button";
import { Field, inputClasses } from "@/components/Field";
import { Alert } from "@/components/Alert";
import { ACADEMIC_SECTIONS } from "@/lib/sections";
import type { Course } from "@/lib/types";

export function CourseFormDialog({
  initial,
  defaultDomain,
  onClose,
  onSaved,
}: {
  initial?: Course | null;
  defaultDomain?: string;
  onClose: () => void;
  onSaved: (course: Course) => void;
}) {
  const { apiFetch } = useAuth();
  const [title, setTitle] = useState(initial?.title ?? "");
  const [courseCode, setCourseCode] = useState(initial?.course_code ?? "");
  const [semester, setSemester] = useState(initial?.semester ?? "");
  const [university, setUniversity] = useState(initial?.university ?? "");
  const [department, setDepartment] = useState(initial?.department ?? "");
  const [description, setDescription] = useState(initial?.description ?? "");
  const [subjectDomain, setSubjectDomain] = useState(
    initial?.subject_domain ?? defaultDomain ?? ""
  );
  const [primaryLanguage, setPrimaryLanguage] = useState(initial?.primary_language ?? "en");
  const [titleError, setTitleError] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const isEditing = Boolean(initial);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const trimmedTitle = title.trim();

    if (!trimmedTitle) {
      setTitleError("Enter a course title.");
      return;
    }

    setTitleError("");
    setError("");
    setSubmitting(true);

    const payload = {
      title: trimmedTitle,
      course_code: isEditing ? courseCode.trim() : courseCode.trim() || undefined,
      semester: isEditing ? semester.trim() : semester.trim() || undefined,
      university: isEditing ? university.trim() : university.trim() || undefined,
      department: isEditing ? department.trim() : department.trim() || undefined,
      description: isEditing ? description.trim() : description.trim() || undefined,
      subject_domain: isEditing ? subjectDomain : subjectDomain || undefined,
      primary_language: primaryLanguage,
    };

    try {
      const res = await apiFetch(
        isEditing ? `/api/courses/${initial!.id}` : "/api/courses",
        {
          method: isEditing ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      );

      if (!res.ok) {
        const detail = await res.json().catch(() => null);
        throw new Error(
          typeof detail?.detail === "string"
            ? detail.detail
            : `Could not ${isEditing ? "save" : "create"} the course. Please try again.`
        );
      }

      const course = (await res.json()) as Course;
      onSaved(course);
      onClose();
    } catch (submitError) {
      setError(
        submitError instanceof Error
          ? submitError.message
          : `Could not ${isEditing ? "save" : "create"} the course.`
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog
      open
      onClose={onClose}
      title={isEditing ? "Edit course" : "Create course"}
      description={
        isEditing
          ? "Update the course details used across your workspace."
          : "Add a course to organize materials, lessons, and study activity."
      }
      size="lg"
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-5">
        {error ? <Alert tone="error">{error}</Alert> : null}

        <Field id="course-title" label="Course title" required error={titleError}>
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

        <div className="grid gap-5 sm:grid-cols-2">
          <Field id="course-code" label="Course code" hint="Optional, e.g. MATH101.">
            {(props) => (
              <input
                {...props}
                value={courseCode}
                onChange={(event) => setCourseCode(event.target.value)}
                className={inputClasses}
                autoComplete="off"
              />
            )}
          </Field>
          <Field id="course-semester" label="Semester" hint="Optional, e.g. Fall 2026.">
            {(props) => (
              <input
                {...props}
                value={semester}
                onChange={(event) => setSemester(event.target.value)}
                className={inputClasses}
                autoComplete="off"
              />
            )}
          </Field>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          <Field id="course-university" label="University">
            {(props) => (
              <input
                {...props}
                value={university}
                onChange={(event) => setUniversity(event.target.value)}
                className={inputClasses}
                autoComplete="organization"
              />
            )}
          </Field>
          <Field id="course-department" label="Department">
            {(props) => (
              <input
                {...props}
                value={department}
                onChange={(event) => setDepartment(event.target.value)}
                className={inputClasses}
                autoComplete="off"
              />
            )}
          </Field>
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          <Field
            id="course-domain"
            label="Academic section"
            hint="Used to group this course in the library."
          >
            {(props) => (
              <select
                {...props}
                value={subjectDomain}
                onChange={(event) => setSubjectDomain(event.target.value)}
                className={inputClasses}
              >
                <option value="">Not specified</option>
                {ACADEMIC_SECTIONS.map((section) => (
                  <option key={section.domain} value={section.domain}>
                    {section.label}
                  </option>
                ))}
              </select>
            )}
          </Field>
          <Field
            id="course-language"
            label="Course language"
            hint="The language of the course materials."
          >
            {(props) => (
              <select
                {...props}
                value={primaryLanguage}
                onChange={(event) => setPrimaryLanguage(event.target.value)}
                className={inputClasses}
              >
                <option value="en">English</option>
                <option value="ar">Arabic</option>
              </select>
            )}
          </Field>
        </div>

        <Field id="course-description" label="Description">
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

        <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
          <Button type="button" variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            {isEditing ? "Save changes" : "Create course"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
