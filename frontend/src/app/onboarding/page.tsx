"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Alert } from "@/components/Alert";
import { Button, LinkButton } from "@/components/Button";
import { Field, inputClasses } from "@/components/Field";
import { useAuth } from "@/components/AuthContext";
import { useTranslation } from "@/lib/translations";
import { Skeleton } from "@/components/Skeleton";
import {
  ArrowRightIcon,
  CheckCircleIcon,
  ChevronRightIcon,
} from "@/components/Icons";

type OnboardingStep =
  | "education"
  | "academic-info"
  | "interests"
  | "learning-goals"
  | "learning-preferences"
  | "study-habits";

const STEP_ORDER: OnboardingStep[] = [
  "education",
  "academic-info",
  "interests",
  "learning-goals",
  "learning-preferences",
  "study-habits",
];

interface EducationLevelOption {
  value: string;
  label: string;
  condition?: "university" | "postgraduate" | "school" | "independent" | "other";
}

const EDUCATION_LEVELS: EducationLevelOption[] = [
  { value: "school", label: "School student" },
  { value: "university", label: "University student" },
  { value: "postgraduate", label: "Postgraduate student" },
  { value: "independent", label: "Independent learner" },
  { value: "other", label: "Other" },
];

const LANGUAGE_CHOICES = [
  { value: "en", label: "English" },
  { value: "ar", label: "العربية (Arabic)" },
  { value: "mixed", label: "Arabic + English" },
  { value: "auto", label: "Automatic adaptation" },
];

const EXPLANATION_PREFERENCES = [
  { value: "simple_explanation", label: "Simple explanation" },
  { value: "detailed_academic", label: "Detailed academic explanation" },
  { value: "step_by_step", label: "Step-by-step teaching" },
  { value: "real_world_examples", label: "Real-world examples" },
  { value: "worked_problems", label: "Worked problems" },
  { value: "visual_explanations", label: "Visual explanations when available" },
];

const TEACHING_INTERACTION_CHOICES = [
  { value: "explain_first_test_me", label: "Explain first, then test me" },
  { value: "ask_questions_during", label: "Ask questions during explanation" },
  { value: "explain_check_after_topic", label: "Explain and check my understanding after each topic" },
  { value: "adapt_automatically", label: "Adapt the approach automatically" },
];

const DAILY_STUDY_TIME_CHOICES = [
  { value: "under_30", label: "Under 30 minutes" },
  { value: "30_60", label: "30-60 minutes" },
  { value: "1_2", label: "1–2 hours" },
  { value: "2_4", label: "2-4 hours" },
  { value: "over_4", label: "More than 4 hours" },
  { value: "variable", label: "Variable" },
];

const STUDY_PLAN_PREFERENCES = [
  { value: "daily", label: "Daily plan" },
  { value: "weekly", label: "Weekly plan" },
  { value: "none", label: "No study plan" },
];

const LEARNING_GOALS = [
  { value: "understand_courses", label: "Understand academic courses" },
  { value: "prepare_exams", label: "Prepare for exams" },
  { value: "solve_exercises", label: "Solve exercises and problems" },
  { value: "learn_new_skills", label: "Learn new skills" },
  { value: "study_new_field", label: "Study a new field" },
  { value: "improve_performance", label: "Improve academic performance" },
  { value: "explore_advanced", label: "Explore advanced topics" },
];

interface OnboardingState {
  education_level: string | null;
  country: string | null;
  institution_type: string | null;
  institution_name: string | null;
  faculty: string | null;
  department: string | null;
  academic_year: string | null;
  subjects: string[];
  academic_interests: string[];
  learning_goals_list: string[];
  learning_difficulties: string[];
  preferred_teaching_language: string | null;
  explanation_preferences: string[];
  teaching_interaction_pref: string | null;
  daily_study_time: string | null;
  study_plan_preference: string | null;
}

const INITIAL_STATE: OnboardingState = {
  education_level: null,
  country: null,
  institution_type: null,
  institution_name: null,
  faculty: null,
  department: null,
  academic_year: null,
  subjects: [],
  academic_interests: [],
  learning_goals_list: [],
  learning_difficulties: [],
  preferred_teaching_language: null,
  explanation_preferences: [],
  teaching_interaction_pref: null,
  daily_study_time: null,
  study_plan_preference: null,
};

export default function OnboardingPage() {
  const router = useRouter();
  const { isAuthenticated, isLoading, apiFetch } = useAuth();
  const { t } = useTranslation();
  const [initialLoading, setInitialLoading] = useState(true);
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [stepErrors, setStepErrors] = useState<Record<string, string>>({});
  const [globalError, setGlobalError] = useState("");
  const [saving, setSaving] = useState(false);
  const [state, setState] = useState<OnboardingState>(INITIAL_STATE);
  const [completed, setCompleted] = useState(false);

  const STEP_TITLES: Record<OnboardingStep, string> = {
    education: t("onboarding.step.education"),
    "academic-info": t("onboarding.step.academic-info"),
    interests: t("onboarding.step.interests"),
    "learning-goals": t("onboarding.step.learning-goals"),
    "learning-preferences": t("onboarding.step.learning-preferences"),
    "study-habits": t("onboarding.step.study-habits"),
  };

  const STEP_DESCRIPTIONS: Record<OnboardingStep, string> = {
    education: t("onboarding.desc.education"),
    "academic-info": t("onboarding.desc.academic-info"),
    interests: t("onboarding.desc.interests"),
    "learning-goals": t("onboarding.desc.learning-goals"),
    "learning-preferences": t("onboarding.desc.learning-preferences"),
    "study-habits": t("onboarding.desc.study-habits"),
  };

  const currentStep = STEP_ORDER[currentStepIndex];
  const progress = Math.round(((currentStepIndex + 1) / STEP_ORDER.length) * 100);

  const isStepComplete = (step: OnboardingStep): boolean => {
    switch (step) {
      case "education":
        return Boolean(state.education_level);
      case "academic-info":
        if (state.education_level === "university" || state.education_level === "postgraduate") {
          return Boolean(state.faculty && state.department && state.academic_year);
        }
        return true;
      case "interests":
        return state.academic_interests.length > 0;
      case "learning-goals":
        return state.learning_goals_list.length > 0;
      case "learning-preferences":
        return Boolean(state.preferred_teaching_language) && state.explanation_preferences.length > 0 && Boolean(state.teaching_interaction_pref);
      case "study-habits":
        return Boolean(state.daily_study_time) && Boolean(state.study_plan_preference);
      default:
        return false;
    }
  };

  const validateCurrentStep = (): string | null => {
    switch (currentStep) {
      case "education":
        if (!state.education_level) return t("onboarding.error.education_level");
        if (
          (state.education_level === "university" || state.education_level === "postgraduate") &&
          !state.institution_name
        ) {
          return t("onboarding.error.institution_name");
        }
        return null;
      case "academic-info":
        if (state.education_level === "university" || state.education_level === "postgraduate") {
          if (!state.faculty) return t("onboarding.error.faculty");
          if (!state.department) return t("onboarding.error.department");
          if (!state.academic_year) return t("onboarding.error.academic_year");
        }
        return null;
      case "interests":
        if (state.academic_interests.length === 0) return t("onboarding.error.interests");
        return null;
      case "learning-goals":
        if (state.learning_goals_list.length === 0) return t("onboarding.error.goals");
        return null;
      case "learning-preferences":
        if (!state.preferred_teaching_language) return t("onboarding.error.language");
        if (state.explanation_preferences.length === 0) return t("onboarding.error.explanation_prefs");
        if (!state.teaching_interaction_pref) return t("onboarding.error.teaching_interaction");
        return null;
      case "study-habits":
        if (!state.daily_study_time) return t("onboarding.error.daily_study_time");
        if (!state.study_plan_preference) return t("onboarding.error.study_plan");
        return null;
      default:
        return null;
    }
  };

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    (async () => {
      try {
        const res = await apiFetch("/api/student/onboarding/status");
        if (!res.ok) {
          if (!cancelled) setGlobalError("Could not load your profile. You can still continue.");
          if (!cancelled) setInitialLoading(false);
          return;
        }
        const data = await res.json();
        if (cancelled) return;
        if (data.onboarding_completed) {
          setCompleted(true);
        } else if (data.profile) {
          const profile = data.profile as unknown as Partial<OnboardingState>;
          setState({
            education_level: profile.education_level ?? null,
            country: profile.country ?? null,
            institution_type: profile.institution_type ?? null,
            institution_name: profile.institution_name ?? null,
            faculty: profile.faculty ?? null,
            department: profile.department ?? null,
            academic_year: profile.academic_year ?? null,
            subjects: Array.isArray(profile.subjects) ? profile.subjects : [],
            academic_interests: Array.isArray(profile.academic_interests) ? profile.academic_interests : [],
            learning_goals_list: Array.isArray(profile.learning_goals_list) ? profile.learning_goals_list : [],
            learning_difficulties: Array.isArray(profile.learning_difficulties) ? profile.learning_difficulties : [],
            preferred_teaching_language: profile.preferred_teaching_language ?? null,
            explanation_preferences: Array.isArray(profile.explanation_preferences) ? profile.explanation_preferences : [],
            teaching_interaction_pref: profile.teaching_interaction_pref ?? null,
            daily_study_time: profile.daily_study_time ?? null,
            study_plan_preference: profile.study_plan_preference ?? null,
          });
          const firstIncomplete = STEP_ORDER.findIndex((step) => !isStepComplete(step));
          if (firstIncomplete >= 0) setCurrentStepIndex(firstIncomplete);
        }
      } catch {
        if (!cancelled) setGlobalError("We could not load your profile. You can still continue.");
      } finally {
        if (!cancelled) {
          setInitialLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, isAuthenticated]);

  const currentStepComplete = isStepComplete(currentStep);

  const saveCurrentStep = useCallback(async () => {
    const error = validateCurrentStep();
    if (error) {
      setStepErrors((prev) => ({ ...prev, [currentStep]: error }));
      return false;
    }
    setStepErrors((prev) => {
      const next = { ...prev };
      delete next[currentStep];
      return next;
    });
    setSaving(true);
    setGlobalError("");
    try {
      const res = await apiFetch("/api/student/onboarding/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...state, step: currentStep }),
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({ detail: "Save failed" }));
        throw new Error(typeof detail.detail === "string" ? detail.detail : t("onboarding.error.save"));
      }
      return true;
    } catch (saveError) {
      setGlobalError(saveError instanceof Error ? saveError.message : t("onboarding.error.save"));
      return false;
    } finally {
      if (!isNaN(currentStepIndex)) setSaving(false);
    }
  }, [apiFetch, currentStep, currentStepIndex, state, validateCurrentStep, t]);

  const handleNext = async () => {
    const ok = await saveCurrentStep();
    if (!ok) return;
    if (currentStepIndex + 1 >= STEP_ORDER.length) {
      await completeOnboarding();
    } else {
      setCurrentStepIndex((i) => i + 1);
    }
  };

  const completeOnboarding = async () => {
    setSaving(true);
    try {
      const res = await apiFetch("/api/student/onboarding/complete", {
        method: "POST",
      });
      if (!res.ok) throw new Error("Could not complete onboarding.");
      setCompleted(true);
    } catch (completeError) {
      setGlobalError(
        completeError instanceof Error ? completeError.message : "Could not complete onboarding."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleSkip = async () => {
    if (currentStepIndex + 1 >= STEP_ORDER.length) {
      setCompleted(true);
      return;
    }
    setCurrentStepIndex((i) => i + 1);
  };

  if (isLoading || initialLoading) {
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
          title="Sign in to set up your academic profile"
          description="Complete a short onboarding to personalize AQVERA for your studies."
        />
      </Shell>
    );
  }

  if (completed) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <div className="rounded-xl border border-border bg-white p-8 text-center sm:p-10">
            <div className="mx-auto mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-white/25 text-ink">
              <CheckCircleIcon size={24} />
            </div>
            <h1 className="font-editorial text-3xl font-semibold text-ink">{t("onboarding.profile_complete")}</h1>
            <p className="mx-auto mt-3 max-w-md text-sm leading-relaxed text-muted">
              Your preferences are saved and will personalize your learning experience. You can edit
              them anytime from Settings.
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

  return (
    <Shell>
      <PageContainer width="3xl">
        <div className="mx-auto max-w-2xl">
          <div className="mb-6">
            <div className="mb-2 flex items-center justify-between text-xs text-muted">
              <span>{t("onboarding.step", { current: currentStepIndex + 1, total: STEP_ORDER.length })}</span>
              <LinkButton href="/dashboard" variant="ghost" size="sm">
                {t("onboarding.skip_for_now")}
              </LinkButton>
            </div>
            <div
              className="h-1.5 w-full overflow-hidden rounded-full bg-surface"
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={progress}
              aria-label="Onboarding progress"
            >
              <div
                className="h-full rounded-full bg-orange transition-all duration-300 motion-reduce:transition-none"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          {globalError ? (
            <Alert tone="error">{globalError}</Alert>
          ) : null}

          <div className="rounded-xl border border-border bg-white p-6 sm:p-8">
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-ink">
              {t("onboarding.title")}
            </p>
            <h1 className="mt-2 font-editorial text-2xl font-semibold text-ink sm:text-3xl">
              {STEP_TITLES[currentStep]}
            </h1>
            <p className="mt-2 text-sm leading-relaxed text-muted">
              {STEP_DESCRIPTIONS[currentStep]}
            </p>

            <div className="mt-8 space-y-6">
              {currentStep === "education" && (
                <EducationStep
                  state={state}
                  setState={setState}
                  errors={stepErrors}
                  currentStep={currentStep}
                />
              )}
              {currentStep === "academic-info" && (
                <AcademicInfoStep
                  state={state}
                  setState={setState}
                  errors={stepErrors}
                  currentStep={currentStep}
                />
              )}
              {currentStep === "interests" && (
                <InterestsStep
                  state={state}
                  setState={setState}
                  errors={stepErrors}
                  currentStep={currentStep}
                />
              )}
              {currentStep === "learning-goals" && (
                <LearningGoalsStep
                  state={state}
                  setState={setState}
                  errors={stepErrors}
                  currentStep={currentStep}
                />
              )}
              {currentStep === "learning-preferences" && (
                <LearningPreferencesStep
                  state={state}
                  setState={setState}
                  errors={stepErrors}
                  currentStep={currentStep}
                />
              )}
              {currentStep === "study-habits" && (
                <StudyHabitsStep
                  state={state}
                  setState={setState}
                  errors={stepErrors}
                  currentStep={currentStep}
                />
              )}
            </div>
          </div>

          <div className="mt-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 text-sm text-muted">
            <span>
              {currentStepIndex} of {STEP_ORDER.length} steps saved
            </span>
            <div className="flex items-center gap-2">
              {currentStepIndex > 0 ? (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setCurrentStepIndex((i) => i - 1)}
                  disabled={saving}
                >
                  <ChevronRightIcon size={14} className="rotate-180" />
                  {t("onboarding.previous")}
                </Button>
              ) : null}
              <Button
                onClick={handleNext}
                loading={saving}
                disabled={!currentStepComplete}
              >
                {currentStepIndex + 1 >= STEP_ORDER.length ? t("onboarding.finish") : t("onboarding.continue")}
                {!saving && currentStepIndex + 1 < STEP_ORDER.length ? <ArrowRightIcon size={16} /> : null}
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={handleSkip}
                disabled={saving}
              >
                {t("onboarding.skip_this_step")}
              </Button>
            </div>
          </div>

          <div className="mt-6 flex items-center gap-2 text-sm text-muted">
            <span>Not ready to finish?</span>
            <LinkButton href="/settings" variant="ghost" size="sm">
              Edit your profile anytime in Settings
            </LinkButton>
          </div>
        </div>
      </PageContainer>
    </Shell>
  );
}

function EducationStep({
  state,
  setState,
  errors,
  currentStep,
}: {
  state: OnboardingState;
  setState: React.Dispatch<React.SetStateAction<OnboardingState>>;
  errors: Record<string, string>;
  currentStep: OnboardingStep;
}) {
  const { t } = useTranslation();
  const eduLabels: Record<string, string> = {
    school: t("onboarding.school"),
    university: t("onboarding.university"),
    postgraduate: t("onboarding.postgraduate"),
    independent: t("onboarding.independent"),
    other: t("onboarding.other"),
  };
  return (
    <div className="space-y-5">
      <Field id="onboarding-education-level" label={t("onboarding.field.education_level")} required error={errors[currentStep]}>
        {(props) => (
          <div {...props} className="space-y-2">
            {EDUCATION_LEVELS.map((option) => (
              <label
                key={option.value}
                className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 text-sm transition-colors ${
                  state.education_level === option.value
                    ? "border-orange bg-orange-light text-ink"
                    : "border-border text-ink hover:bg-surface/60"
                }`}
              >
                <input
                  type="radio"
                  name="education-level"
                  value={option.value}
                  checked={state.education_level === option.value}
                  onChange={() => {
                    setState((prev) => ({
                      ...prev,
                      education_level: option.value,
                      institution_type: option.value === "university" || option.value === "postgraduate" ? "university" : null,
                      institution_name: null,
                      faculty: null,
                      department: null,
                      academic_year: null,
                    }));
                  }}
                  className="h-4 w-4 accent-orange"
                />
                {eduLabels[option.value]}
              </label>
            ))}
          </div>
        )}
      </Field>

      {(state.education_level === "university" || state.education_level === "postgraduate") && (
        <>
           <Field id="onboarding-country" label={t("onboarding.field.country")}>
            {(props) => (
              <input
                {...props}
                value={state.country || ""}
                onChange={(event) => setState((prev) => ({ ...prev, country: event.target.value }))}
                className={inputClasses}
                placeholder={t("onboarding.placeholder.country")}
              />
            )}
          </Field>
          <Field id="onboarding-institution-name" label={t("onboarding.field.institution_name")}>
            {(props) => (
              <input
                {...props}
                value={state.institution_name || ""}
                onChange={(event) => setState((prev) => ({ ...prev, institution_name: event.target.value }))}
                className={inputClasses}
                placeholder={t("onboarding.placeholder.institution")}
              />
            )}
          </Field>
      </>)}

      {state.education_level === "school" && (
        <Field id="onboarding-school-name" label="School / institution name (optional)">
          {(props) => (
            <input
              {...props}
              value={state.institution_name || ""}
              onChange={(event) => setState((prev) => ({ ...prev, institution_name: event.target.value }))}
              className={inputClasses}
              placeholder={t("onboarding.placeholder.school")}
            />
          )}
        </Field>
      )}
    </div>
  );
}

function AcademicInfoStep({
  state,
  setState,
  errors,
  currentStep,
}: {
  state: OnboardingState;
  setState: React.Dispatch<React.SetStateAction<OnboardingState>>;
  errors: Record<string, string>;
  currentStep: OnboardingStep;
}) {
  const { t } = useTranslation();
  const showUniversityFields =
    state.education_level === "university" || state.education_level === "postgraduate";

  return (
    <div className="space-y-5">
      {showUniversityFields ? (
        <>
          <Field id="onboarding-faculty" label={t("onboarding.field.faculty")} required error={errors[currentStep]}>
            {(props) => (
              <input
                {...props}
                value={state.faculty || ""}
                onChange={(event) => setState((prev) => ({ ...prev, faculty: event.target.value }))}
                className={inputClasses}
                placeholder={t("onboarding.placeholder.faculty")}
              />
            )}
          </Field>
          <Field id="onboarding-department" label={t("onboarding.field.department")} required error={errors[currentStep]}>
            {(props) => (
              <input
                {...props}
                value={state.department || ""}
                onChange={(event) => setState((prev) => ({ ...prev, department: event.target.value }))}
                className={inputClasses}
                placeholder={t("onboarding.placeholder.department")}
              />
            )}
          </Field>
          <Field id="onboarding-academic-year" label="Current academic year" required error={errors[currentStep]}>
            {(props) => (
              <select {...props} value={state.academic_year || ""} onChange={(event) => setState((prev) => ({ ...prev, academic_year: event.target.value }))} className={inputClasses}>
                <option value="">Select your year</option>
                <option value="foundation">Foundation year</option>
                <option value="year_1">Year 1</option>
                <option value="year_2">Year 2</option>
                <option value="year_3">Year 3</option>
                <option value="year_4">Year 4</option>
                <option value="year_5">Year 5</option>
                <option value="masters_year_1">Master&apos;s year 1</option>
                <option value="masters_year_2">Master&apos;s year 2</option>
                <option value="phd_year_1">PhD year 1</option>
                <option value="phd_year_2">PhD year 2</option>
                <option value="phd_year_3">PhD year 3</option>
                <option value="phd_year_4">PhD year 4</option>
                <option value="other">Other</option>
              </select>
            )}
          </Field>
          <Field id="onboarding-subjects" label="Current subjects or courses">
            {(props) => (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-2">
                  Separate subjects with commas.
                </p>
                <div {...props} className="space-y-2">
                  <input
                    id="onboarding-subjects-input"
                    value={state.subjects.join(", ")}
                    onChange={(event) => {
                      const raw = event.target.value;
                      setState((prev) => ({
                        ...prev,
                        subjects: raw
                          .split(",")
                          .map((s) => s.trim())
                          .filter(Boolean),
                      }));
                    }}
                    className={inputClasses}
                    placeholder={t("onboarding.placeholder.subjects")}
                  />
                  {state.subjects.length > 0 && (
                    <p className="mt-1 text-xs text-muted">
                      {state.subjects.length} subject(s): {state.subjects.join(", ")}
                    </p>
                  )}
                </div>
              </div>
            )}
          </Field>
        </>
      ) : (
        <div className="rounded-lg border border-border bg-surface/50 p-4">
          <p className="text-sm text-muted">
            Faculty, department, and academic year are shown for university and postgraduate students.
            Since you selected &quot;{state.education_level}&quot;, these fields are not applicable.
          </p>
        </div>
      )}
    </div>
  );
}

function InterestsStep({
  state,
  setState,
  errors,
  currentStep,
}: {
  state: OnboardingState;
  setState: React.Dispatch<React.SetStateAction<OnboardingState>>;
  errors: Record<string, string>;
  currentStep: OnboardingStep;
}) {
  function toggle(interest: string) {
    setState((prev) => ({
      ...prev,
      academic_interests: prev.academic_interests.includes(interest)
        ? prev.academic_interests.filter((i) => i !== interest)
        : [...prev.academic_interests, interest],
    }));
  }

  return (
    <div className="space-y-4">
      <p className="text-sm leading-relaxed text-muted">
        Select all academic fields that interest you. These help AQVERA recommend relevant
        courses and topics.
      </p>
      <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-4">
        {[
          "programming",
          "mathematics",
          "physics",
          "chemistry",
          "biology",
          "engineering",
          "economics",
          "history",
          "literature",
          "psychology",
          "philosophy",
          "arabic_language",
          "english_language",
          "medicine",
          "geography",
          "sociology",
        ].map((interest) => {
          const checked = state.academic_interests.includes(interest);
          const label = interest
            .split("_")
            .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
            .join(" ");
          return (
            <label
              key={interest}
              className={`flex cursor-pointer items-center gap-2 rounded-md border p-2 text-sm transition-colors ${
                checked
                  ? "border-orange bg-orange-light text-ink"
                  : "border-transparent text-ink hover:bg-surface/70"
              }`}
            >
              <input
                type="checkbox"
                checked={checked}
                onChange={() => toggle(interest)}
                className="mt-0.5 h-4 w-4 accent-orange"
              />
              {label}
            </label>
          );
        })}
      </div>
      <p className="mt-2 text-xs text-muted">
        {state.academic_interests.length} selected.
        {errors[currentStep] ? ` ${errors[currentStep]}` : ""}
      </p>
    </div>
  );
}

function LearningGoalsStep({
  state,
  setState,
  errors,
  currentStep,
}: {
  state: OnboardingState;
  setState: React.Dispatch<React.SetStateAction<OnboardingState>>;
  errors: Record<string, string>;
  currentStep: OnboardingStep;
}) {
  function toggle(goal: string) {
    setState((prev) => ({
      ...prev,
      learning_goals_list: prev.learning_goals_list.includes(goal)
        ? prev.learning_goals_list.filter((g) => g !== goal)
        : [...prev.learning_goals_list, goal],
    }));
  }

  return (
    <div className="space-y-4">
      <p className="text-sm leading-relaxed text-muted">
        What are your main learning goals? Select all that apply.
      </p>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {LEARNING_GOALS.map((goal) => {
          const checked = state.learning_goals_list.includes(goal.value);
          return (
            <label
              key={goal.value}
              className={`flex cursor-pointer items-center gap-2 rounded-md border p-3 text-sm transition-colors ${
                checked
                  ? "border-orange bg-orange-light text-ink"
                  : "border-transparent text-ink hover:bg-surface/70"
              }`}
            >
              <input
                type="checkbox"
                checked={checked}
                onChange={() => toggle(goal.value)}
                className="mt-0.5 h-4 w-4 accent-orange"
              />
              {goal.label}
            </label>
          );
        })}
      </div>
      <p className="mt-2 text-xs text-muted">
        {state.learning_goals_list.length} selected.
        {errors[currentStep] ? ` ${errors[currentStep]}` : ""}
      </p>
    </div>
  );
}

function LearningPreferencesStep({
  state,
  setState,
  errors,
  currentStep,
}: {
  state: OnboardingState;
  setState: React.Dispatch<React.SetStateAction<OnboardingState>>;
  errors: Record<string, string>;
  currentStep: OnboardingStep;
}) {
  const { t } = useTranslation();
  const languageLabels: Record<string, string> = {
    en: t("onboarding.language.english"),
    ar: t("onboarding.language.arabic"),
    mixed: t("onboarding.language.mixed"),
    auto: t("onboarding.language.auto"),
  };
  const tiLabels: Record<string, string> = {
    explain_first_test_me: t("onboarding.ti.explain_first_test_me"),
    ask_questions_during: t("onboarding.ti.ask_questions_during"),
    explain_check_after_topic: t("onboarding.ti.explain_check_after_topic"),
    adapt_automatically: t("onboarding.ti.adapt_automatically"),
  };
  function toggleExplanation(pref: string) {
    setState((prev) => ({
      ...prev,
      explanation_preferences: prev.explanation_preferences.includes(pref)
        ? prev.explanation_preferences.filter((p) => p !== pref)
        : [...prev.explanation_preferences, pref],
    }));
  }

  const isRTL = state.preferred_teaching_language === "ar";

  return (
    <div className="space-y-6">
      <Field
        id="onboarding-preferred-language"
        label={t("onboarding.field.language")}
        required
        error={errors[currentStep]}
      >
        {(props) => (
          <div {...props} className="space-y-2">
            {LANGUAGE_CHOICES.map((option) => (
              <label
                key={option.value}
                className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 text-sm transition-colors ${
                  state.preferred_teaching_language === option.value
                    ? "border-orange bg-orange-light text-ink"
                    : "border-border text-ink hover:bg-surface/60"
                }`}
                dir={isRTL ? "rtl" : "ltr"}
              >
                <input
                  type="radio"
                  name="preferred-language"
                  value={option.value}
                  checked={state.preferred_teaching_language === option.value}
                  onChange={() => setState((prev) => ({ ...prev, preferred_teaching_language: option.value }))}
                  className="h-4 w-4 accent-orange"
                />
                {languageLabels[option.value]}
              </label>
            ))}
          </div>
        )}
      </Field>

      <Field id="onboarding-explanation-prefs" label="Preferred explanation styles">
        {(_props) => (
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-2">
              Select all that apply.
            </p>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {EXPLANATION_PREFERENCES.map((pref) => {
                const checked = state.explanation_preferences.includes(pref.value);
                return (
                  <label
                    key={pref.value}
                    className={`flex cursor-pointer items-center gap-2 rounded-md border p-2 text-sm transition-colors ${
                      checked
                        ? "border-orange bg-orange-light text-ink"
                        : "border-transparent text-ink hover:bg-surface/70"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleExplanation(pref.value)}
                      className="mt-0.5 h-4 w-4 accent-orange"
                    />
                    {pref.label}
                  </label>
                );
              })}
            </div>
            <p className="mt-1 text-xs text-muted">
              {state.explanation_preferences.length} selected.
            </p>
          </div>
        )}
      </Field>

      <Field id="onboarding-teaching-interaction" label={t("onboarding.field.teaching_interaction")} required error={errors[currentStep]}>
        {(props) => (
          <div {...props} className="space-y-2">
            {TEACHING_INTERACTION_CHOICES.map((item) => (
              <label
                key={item.value}
                className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 text-sm transition-colors ${
                  state.teaching_interaction_pref === item.value
                    ? "border-orange bg-orange-light text-ink"
                    : "border-border text-ink hover:bg-surface/60"
                }`}
              >
                <input
                  type="radio"
                  name="teaching-interaction"
                  value={item.value}
                  checked={state.teaching_interaction_pref === item.value}
                  onChange={() => setState((prev) => ({ ...prev, teaching_interaction_pref: item.value }))}
                  className="h-4 w-4 accent-orange"
                />
                {tiLabels[item.value]}
              </label>
            ))}
          </div>
        )}
      </Field>
    </div>
  );
}

function StudyHabitsStep({
  state,
  setState,
  errors,
  currentStep,
}: {
  state: OnboardingState;
  setState: React.Dispatch<React.SetStateAction<OnboardingState>>;
  errors: Record<string, string>;
  currentStep: OnboardingStep;
}) {
  const { t } = useTranslation();
  return (
    <div className="space-y-5">
      <Field id="onboarding-daily-study-time" label={t("onboarding.field.daily_study_time")} required error={errors[currentStep]}>
        {(props) => (
          <div {...props} className="space-y-2">
            {DAILY_STUDY_TIME_CHOICES.map((choice) => (
              <label
                key={choice.value}
                className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 text-sm transition-colors ${
                  state.daily_study_time === choice.value
                    ? "border-orange bg-orange-light text-ink"
                    : "border-border text-ink hover:bg-surface/60"
                }`}
              >
                <input
                  type="radio"
                  name="daily-study-time"
                  value={choice.value}
                  checked={state.daily_study_time === choice.value}
                  onChange={() => setState((prev) => ({ ...prev, daily_study_time: choice.value }))}
                  className="h-4 w-4 accent-orange"
                />
                {choice.label}
              </label>
            ))}
          </div>
        )}
      </Field>

      <Field id="onboarding-study-plan-preference" label={t("onboarding.field.study_plan")} required error={errors[currentStep]}>
        {(props) => (
          <div {...props} className="space-y-2">
            {STUDY_PLAN_PREFERENCES.map((choice) => (
              <label
                key={choice.value}
                className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 text-sm transition-colors ${
                  state.study_plan_preference === choice.value
                    ? "border-orange bg-orange-light text-ink"
                    : "border-border text-ink hover:bg-surface/60"
                }`}
              >
                <input
                  type="radio"
                  name="study-plan-preference"
                  value={choice.value}
                  checked={state.study_plan_preference === choice.value}
                  onChange={() => setState((prev) => ({ ...prev, study_plan_preference: choice.value }))}
                  className="h-4 w-4 accent-orange"
                />
                {choice.label}
              </label>
            ))}
          </div>
        )}
      </Field>
    </div>
  );
}
