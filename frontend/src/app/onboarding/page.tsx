"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Alert } from "@/components/Alert";
import { Button, LinkButton } from "@/components/Button";
import { Field, inputClasses } from "@/components/Field";
import { Skeleton } from "@/components/Skeleton";
import { useAuth } from "@/components/AuthContext";
import { ACADEMIC_SECTIONS } from "@/lib/sections";
import {
  ArrowRightIcon,
  CheckCircleIcon,
  CheckIcon,
  GraduationIcon,
  SparkIcon,
  UploadIcon,
} from "@/components/Icons";

type OnboardingStep = "welcome" | "language" | "interests" | "course" | "material" | "tutor";

const STEP_ORDER: OnboardingStep[] = [
  "welcome",
  "language",
  "interests",
  "course",
  "material",
  "tutor",
];

const STEP_TITLES: Record<OnboardingStep, string> = {
  welcome: "Welcome to AQVERA",
  language: "Choose your study language",
  interests: "Choose your study areas",
  course: "Create your first course",
  material: "Add your first material",
  tutor: "Meet your study companion",
};

const STEP_KEYS: Record<OnboardingStep, string> = {
  welcome: "welcome_seen",
  language: "language_selected",
  interests: "interests_selected",
  course: "first_course_created",
  material: "first_material_uploaded",
  tutor: "tutor_introduced",
};

interface OnboardingProgress {
  welcome_seen: boolean;
  language_selected: boolean;
  interests_selected: boolean;
  first_course_created: boolean;
  first_material_uploaded: boolean;
  tutor_introduced: boolean;
  completed: boolean;
}

export default function OnboardingPage() {
  const router = useRouter();
  const { isAuthenticated, isLoading, getOnboarding, completeOnboardingStep, updatePreferences } =
    useAuth();
  const [initialLoading, setInitialLoading] = useState(true);
  const [currentStep, setCurrentStep] = useState<OnboardingStep>("welcome");
  const [finished, setFinished] = useState(false);
  const [advancing, setAdvancing] = useState(false);
  const [stepError, setStepError] = useState("");
  const [selectedDomains, setSelectedDomains] = useState<string[]>([]);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        const data = (await getOnboarding()) as OnboardingProgress | null;
        if (cancelled) return;
        if (data) {
          if (data.completed) {
            setFinished(true);
          } else {
            const next = STEP_ORDER.find((step) => !data[STEP_KEYS[step] as keyof OnboardingProgress]);
            if (next) setCurrentStep(next);
          }
        }
      } catch {
        if (!cancelled) setLoadError("We could not load your setup progress. You can still continue.");
      } finally {
        if (!cancelled) setInitialLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [getOnboarding, isAuthenticated]);

  const advance = useCallback(() => {
    const index = STEP_ORDER.indexOf(currentStep);
    if (index + 1 >= STEP_ORDER.length) {
      setFinished(true);
    } else {
      setCurrentStep(STEP_ORDER[index + 1]);
    }
  }, [currentStep]);

  async function markStep(step: OnboardingStep, action?: () => Promise<void>) {
    setAdvancing(true);
    setStepError("");
    try {
      if (action) await action();
      await completeOnboardingStep(STEP_KEYS[step]);
      advance();
      return true;
    } catch (error) {
      setStepError(
        error instanceof Error ? error.message : "We could not save this step. Please try again."
      );
      return false;
    } finally {
      setAdvancing(false);
    }
  }

  if (isLoading || (isAuthenticated && initialLoading)) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <div className="mx-auto max-w-2xl space-y-5">
            <Skeleton className="h-4 w-28" />
            <Skeleton className="h-64 w-full rounded-xl" />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired
          title="Sign in to set up your account"
          description="Complete a short setup to add your first course and material."
        />
      </Shell>
    );
  }

  if (finished) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <div className="rounded-xl border border-border bg-white p-8 text-center sm:p-10">
            <div className="mx-auto mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-white/25 text-ink">
              <CheckCircleIcon size={24} />
            </div>
            <h1 className="font-editorial text-3xl font-semibold text-ink">Setup complete</h1>
            <p className="mx-auto mt-3 max-w-md text-sm leading-relaxed text-muted">
              Your workspace is ready. Open your dashboard, add another course, or upload study
              material to get started.
            </p>
            <div className="mt-7 flex flex-wrap justify-center gap-3">
              <Button onClick={() => router.push("/dashboard")}>
                Go to dashboard
                <ArrowRightIcon size={16} />
              </Button>
              <LinkButton href="/courses" variant="secondary">
                Open course library
              </LinkButton>
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  const stepIndex = STEP_ORDER.indexOf(currentStep);
  const progress = Math.round(((stepIndex + 1) / STEP_ORDER.length) * 100);

  return (
    <Shell>
      <PageContainer width="3xl">
        <div className="mx-auto max-w-2xl">
          <div className="mb-6">
            <div className="mb-2 flex items-center justify-between text-xs text-muted">
              <span>
                Step {stepIndex + 1} of {STEP_ORDER.length}
              </span>
              <Link href="/dashboard" className="underline-offset-4 hover:text-ink hover:underline">
                Skip setup for now
              </Link>
            </div>
            <div
              className="h-1.5 w-full overflow-hidden rounded-full bg-surface"
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={progress}
              aria-label="Setup progress"
            >
              <div
                className="h-full rounded-full bg-navy transition-all duration-300 motion-reduce:transition-none"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          <div className="rounded-xl border border-border bg-white p-6 sm:p-8">
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-ink">
              Getting started
            </p>
            <h1 className="mt-2 font-editorial text-2xl font-semibold text-ink sm:text-3xl">
              {STEP_TITLES[currentStep]}
            </h1>

            <div className="mt-6 space-y-5">
              {loadError ? <Alert tone="info">{loadError}</Alert> : null}
              {stepError ? (
                <Alert tone="error" title="Step not saved">
                  {stepError}
                </Alert>
              ) : null}

              {currentStep === "welcome" ? (
                <WelcomeStep
                  advancing={advancing}
                  onContinue={() => void markStep("welcome")}
                />
              ) : null}

              {currentStep === "language" ? (
                <LanguageStep
                  advancing={advancing}
                  onContinue={(language) =>
                    void markStep("language", () => updatePreferences({ language }))
                  }
                />
              ) : null}

              {currentStep === "interests" ? (
                <InterestsStep
                  advancing={advancing}
                  onContinue={(domains) => {
                    setSelectedDomains(domains);
                    void markStep("interests");
                  }}
                />
              ) : null}

              {currentStep === "course" ? (
                <CourseStep
                  advancing={advancing}
                  defaultDomain={selectedDomains[0]}
                  onContinue={() => void markStep("course")}
                />
              ) : null}

              {currentStep === "material" ? (
                <MaterialStep
                  advancing={advancing}
                  onContinue={() => void markStep("material")}
                />
              ) : null}

              {currentStep === "tutor" ? (
                <TutorStep advancing={advancing} onContinue={() => void markStep("tutor")} />
              ) : null}
            </div>
          </div>

          <div className="mt-5 flex items-center justify-between gap-4 text-sm text-muted">
            <span>
              {stepIndex} of {STEP_ORDER.length} steps complete
            </span>
            <Link href="/settings" className="underline-offset-4 hover:text-ink hover:underline">
              Account settings
            </Link>
          </div>
        </div>
      </PageContainer>
    </Shell>
  );
}

function StepActions({
  advancing,
  label,
  onContinue,
  secondary,
}: {
  advancing: boolean;
  label: string;
  onContinue: () => void;
  secondary?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col-reverse gap-3 pt-2 sm:flex-row sm:items-center sm:justify-between">
      <div>{secondary}</div>
      <Button onClick={onContinue} loading={advancing}>
        {label}
        {!advancing ? <ArrowRightIcon size={16} /> : null}
      </Button>
    </div>
  );
}

function WelcomeStep({ advancing, onContinue }: { advancing: boolean; onContinue: () => void }) {
  return (
    <div>
      <div className="flex items-start gap-4 rounded-lg border border-border bg-surface/60 p-4">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-white text-ink">
          <GraduationIcon size={20} />
        </span>
        <p className="text-sm leading-relaxed text-ink">
          AQVERA keeps your courses, materials, notes, flashcards, and assessments in one academic
          workspace. AI tutoring becomes available when a provider is configured.
        </p>
      </div>
      <ul className="mt-4 space-y-2.5">
        {[
          "Create a course for each subject you study.",
          "Upload materials so your course has source content.",
          "Use notes, flashcards, and assessments to study.",
        ].map((item) => (
          <li key={item} className="flex items-start gap-2.5 text-sm text-ink">
            <CheckIcon size={16} className="mt-0.5 shrink-0 text-ink" />
            {item}
          </li>
        ))}
      </ul>
      <StepActions advancing={advancing} label="Get started" onContinue={onContinue} />
    </div>
  );
}

function LanguageStep({
  advancing,
  onContinue,
}: {
  advancing: boolean;
  onContinue: (language: string) => void;
}) {
  const [language, setLanguage] = useState("en");

  return (
    <div>
      <p className="text-sm leading-relaxed text-muted">
        Choose the language AQVERA should use for AI explanations and generated study content.
        The interface itself is currently in English.
      </p>
      <fieldset className="mt-4">
        <legend className="sr-only">Study content language</legend>
        <div className="space-y-2.5">
          {[
            { code: "en", label: "English" },
            { code: "ar", label: "العربية (Arabic)" },
          ].map((option) => (
            <label
              key={option.code}
              className={`flex cursor-pointer items-center gap-3 rounded-lg border px-4 py-3 text-sm transition-colors ${
                language === option.code
                  ? "border-border bg-white/20 text-ink"
                  : "border-border text-ink hover:bg-surface/60"
              }`}
            >
              <input
                type="radio"
                name="study-language"
                value={option.code}
                checked={language === option.code}
                onChange={() => setLanguage(option.code)}
                className="h-4 w-4 accent-blue"
              />
              {option.label}
            </label>
          ))}
        </div>
      </fieldset>
      <p className="mt-3 text-xs text-muted">Additional languages are planned.</p>
      <StepActions
        advancing={advancing}
        label="Save language"
        onContinue={() => onContinue(language)}
      />
    </div>
  );
}

function InterestsStep({
  advancing,
  onContinue,
}: {
  advancing: boolean;
  onContinue: (domains: string[]) => void;
}) {
  const [selected, setSelected] = useState<string[]>([]);

  function toggle(domain: string) {
    setSelected((current) =>
      current.includes(domain) ? current.filter((item) => item !== domain) : [...current, domain]
    );
  }

  return (
    <div>
      <p className="text-sm leading-relaxed text-muted">
        Choose the academic areas you plan to study. Your first choice pre-fills the course you
        create in the next step. These selections are not used for recommendations yet.
      </p>
      <fieldset className="mt-4 max-h-80 overflow-y-auto rounded-lg border border-border p-3">
        <legend className="sr-only">Study areas</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {ACADEMIC_SECTIONS.map((section) => {
            const checked = selected.includes(section.domain);
            return (
              <label
                key={section.id}
                className={`flex cursor-pointer items-start gap-2.5 rounded-md border px-3 py-2 text-sm transition-colors ${
                  checked
                    ? "border-border bg-white/20 text-ink"
                    : "border-transparent text-ink hover:bg-surface/70"
                }`}
              >
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggle(section.domain)}
                  className="mt-0.5 h-4 w-4 accent-blue"
                />
                <span className="leading-snug">{section.label}</span>
              </label>
            );
          })}
        </div>
      </fieldset>
      <p className="mt-2 text-xs text-muted">
        {selected.length} selected. You can change this later.
      </p>
      <StepActions
        advancing={advancing}
        label="Continue"
        onContinue={() => onContinue(selected)}
        secondary={
          <Button variant="ghost" size="sm" onClick={() => onContinue([])} disabled={advancing}>
            Skip this step
          </Button>
        }
      />
    </div>
  );
}

function CourseStep({
  advancing,
  defaultDomain,
  onContinue,
}: {
  advancing: boolean;
  defaultDomain?: string;
  onContinue: () => void;
}) {
  const { apiFetch } = useAuth();
  const [title, setTitle] = useState("");
  const [domain, setDomain] = useState(defaultDomain || ACADEMIC_SECTIONS[0].domain);
  const [fieldError, setFieldError] = useState("");
  const [error, setError] = useState("");
  const [creating, setCreating] = useState(false);
  const [created, setCreated] = useState(false);

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    if (created) {
      onContinue();
      return;
    }
    const trimmed = title.trim();
    if (!trimmed) {
      setFieldError("Enter a course title.");
      return;
    }
    setCreating(true);
    setError("");
    setFieldError("");
    try {
      const res = await apiFetch("/api/courses", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: trimmed, subject_domain: domain }),
      });
      if (!res.ok) throw new Error("We could not create the course. Please try again.");
      setCreated(true);
      onContinue();
    } catch (createError) {
      setError(createError instanceof Error ? createError.message : "We could not create the course.");
    } finally {
      setCreating(false);
    }
  }

  return (
    <form onSubmit={handleCreate} className="space-y-5" noValidate>
      {error ? <Alert tone="error">{error}</Alert> : null}
      {created ? (
        <Alert tone="success">
          Course created. Continue to the next step.
        </Alert>
      ) : null}
      <Field id="onboarding-course-title" label="Course title" required error={fieldError}>
        {(props) => (
          <input
            {...props}
            value={title}
            onChange={(event) => {
              setTitle(event.target.value);
              if (fieldError) setFieldError("");
            }}
            className={inputClasses}
            placeholder="e.g. Introduction to Calculus"
            autoComplete="off"
            disabled={created}
          />
        )}
      </Field>
      <Field id="onboarding-course-domain" label="Academic section">
        {(props) => (
          <select
            {...props}
            value={domain}
            onChange={(event) => setDomain(event.target.value)}
            className={inputClasses}
            disabled={created}
          >
            {ACADEMIC_SECTIONS.map((section) => (
              <option key={section.domain} value={section.domain}>
                {section.label}
              </option>
            ))}
          </select>
        )}
      </Field>
      <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:items-center sm:justify-between">
        <Button type="button" variant="ghost" size="sm" onClick={onContinue} disabled={creating || advancing}>
          Skip this step
        </Button>
        <Button type="submit" loading={creating || advancing}>
          {created ? "Continue" : "Create course"}
          {!creating && !advancing ? <ArrowRightIcon size={16} /> : null}
        </Button>
      </div>
    </form>
  );
}

function MaterialStep({ advancing, onContinue }: { advancing: boolean; onContinue: () => void }) {
  const { apiFetch } = useAuth();
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [uploaded, setUploaded] = useState(false);

  async function handleUpload() {
    if (uploaded) {
      onContinue();
      return;
    }
    if (!file) {
      setError("Choose a file to upload.");
      return;
    }
    setUploading(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await apiFetch("/api/materials/upload", { method: "POST", body: formData });
      if (!res.ok) {
        const detail = await res.json().catch(() => null);
        throw new Error(
          typeof detail?.detail === "string"
            ? detail.detail
            : "We could not upload this file. Please try again."
        );
      }
      setUploaded(true);
      onContinue();
    } catch (uploadError) {
      setError(uploadError instanceof Error ? uploadError.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="space-y-5">
      {error ? <Alert tone="error">{error}</Alert> : null}
      {uploaded ? <Alert tone="success">Material uploaded. Continue to the next step.</Alert> : null}
      <div className="rounded-lg border border-dashed border-border bg-surface/50 p-5 text-center">
        <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-md bg-white text-ink">
          <UploadIcon size={20} />
        </div>
        <label htmlFor="onboarding-material" className="block text-sm font-medium text-ink">
          Choose a study file
        </label>
        <p className="mt-1 text-xs text-muted">PDF, DOCX, PPTX, or TXT.</p>
        <input
          id="onboarding-material"
          type="file"
          accept=".pdf,.docx,.pptx,.txt"
          onChange={(event) => {
            setFile(event.target.files?.[0] ?? null);
            setError("");
          }}
          disabled={uploaded}
          className="mt-3 w-full text-sm text-muted file:mr-3 file:rounded-md file:border file:border-border file:bg-white file:px-3 file:py-2 file:text-sm file:font-medium file:text-ink hover:file:bg-surface"
        />
        {file ? <p className="mt-2 break-all text-xs text-ink">{file.name}</p> : null}
      </div>
      <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:items-center sm:justify-between">
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={onContinue}
          disabled={uploading || advancing}
        >
          Skip this step
        </Button>
        <Button onClick={() => void handleUpload()} loading={uploading || advancing}>
          {uploaded ? "Continue" : "Upload material"}
          {!uploading && !advancing ? <ArrowRightIcon size={16} /> : null}
        </Button>
      </div>
    </div>
  );
}

function TutorStep({ advancing, onContinue }: { advancing: boolean; onContinue: () => void }) {
  const { apiFetch } = useAuth();
  const [status, setStatus] = useState<{ configured: boolean; message: string | null } | null>(
    null
  );

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch("/api/conversations/ai-status");
        if (!res.ok) return;
        const data = (await res.json()) as { configured: boolean; message: string | null };
        if (!cancelled) setStatus(data);
      } catch {
        if (!cancelled) {
          setStatus({
            configured: false,
            message:
              "We could not check the AI provider status. You can finish setup and check the conversation page later.",
          });
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch]);

  return (
    <div>
      <div className="flex items-start gap-4 rounded-lg border border-border bg-surface/60 p-4">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-white text-ink">
          <SparkIcon size={20} />
        </span>
        <div className="min-w-0">
          <p className="text-sm font-medium text-ink">
            {status?.configured ? "Your AI study companion is ready" : "AI study companion"}
          </p>
          <p className="mt-1 text-sm leading-relaxed text-muted">
            {status === null
              ? "Checking whether an AI provider is configured…"
              : status.configured
                ? "Ask questions about your course materials and get answers with source citations."
                : status.message ||
                  "No live AI provider is configured yet. You can still use notes, flashcards, and assessments while one is added."}
          </p>
        </div>
      </div>
      <p className="mt-3 text-xs leading-relaxed text-muted">
        AQVERA never presents offline mock output as a real AI answer. The conversation page shows
        the provider status before you ask a question.
      </p>
      <StepActions advancing={advancing} label="Finish setup" onContinue={onContinue} />
    </div>
  );
}
