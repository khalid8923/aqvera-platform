"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Alert } from "@/components/Alert";
import { Skeleton } from "@/components/Skeleton";
import { Field, inputClasses } from "@/components/Field";
import { useAuth } from "@/components/AuthContext";
import { useTheme } from "@/components/ThemeProvider";
import {
  CheckCircleIcon,
  ClockIcon,
  LogOutIcon,
  MailIcon,
  SettingsIcon,
  UserIcon,
} from "@/components/Icons";

const ONBOARDING_STEPS: Array<{ key: string; label: string }> = [
  { key: "welcome_seen", label: "Welcome seen" },
  { key: "language_selected", label: "Language selected" },
  { key: "interests_selected", label: "Interests selected" },
  { key: "first_course_created", label: "First course created" },
  { key: "first_material_uploaded", label: "First material uploaded" },
  { key: "tutor_introduced", label: "Tutor introduced" },
];

function formatTitleCase(value: string): string {
  return value
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

interface Preferences {
  language: string;
  theme: string;
  email_notifications: boolean;
  study_reminders: boolean;
}

interface Onboarding {
  welcome_seen: boolean;
  language_selected: boolean;
  interests_selected: boolean;
  first_course_created: boolean;
  first_material_uploaded: boolean;
  tutor_introduced: boolean;
  completed: boolean;
}

export default function SettingsPage() {
  const {
    user,
    isAuthenticated,
    isLoading,
    updateProfile,
    updatePreferences,
    getPreferences,
    getOnboarding,
    apiFetch,
    logout,
  } = useAuth();
  const [prefs, setPrefs] = useState<Preferences | null>(null);
  const [onboarding, setOnboarding] = useState<Onboarding | null>(null);
  const [profileEdit, setProfileEdit] = useState(false);
  const [academicProfileEdit, setAcademicProfileEdit] = useState(false);
  const [editName, setEditName] = useState("");
  const [profileError, setProfileError] = useState("");
  const [profileSaved, setProfileSaved] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);
  const [prefLanguage, setPrefLanguage] = useState("en");
  const [prefTheme, setPrefTheme] = useState<"light" | "dark" | "system">("system");
  const [emailNotifications, setEmailNotifications] = useState(true);
  const [studyReminders, setStudyReminders] = useState(true);
  const [prefError, setPrefError] = useState("");
  const [prefSaved, setPrefSaved] = useState(false);
  const [savingPrefs, setSavingPrefs] = useState(false);
  const { setTheme } = useTheme();

  // --- Academic profile ---
  const [academicProfile, setAcademicProfile] = useState<{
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
    onboarding_completed: boolean;
    onboarding_step: string | null;
    profile_updated_at: string | null;
  } | null>(null);
  const [academicProfileSaving, setAcademicProfileSaving] = useState(false);
  const [academicProfileError, setAcademicProfileError] = useState("");
  const [academicProfileSaved, setAcademicProfileSaved] = useState(false);

  // --- Teaching preferences (AI tutor) ---
  const [tpLoading, setTpLoading] = useState(false);
  const [tpSaving, setTpSaving] = useState(false);
  const [tpError, setTpError] = useState("");
  const [tpSaved, setTpSaved] = useState(false);
  const [tpDepth, setTpDepth] = useState("standard");
  const [tpStyle, setTpStyle] = useState("step_by_step");
  const [tpFormat, setTpFormat] = useState("structured_explanations");
  const [tpLanguage, setTpLanguage] = useState("en");
  const [tpPace, setTpPace] = useState("normal");
  const [tpDifficulty, setTpDifficulty] = useState("adaptive");
  const [tpInteraction, setTpInteraction] = useState("explain_then_practice");

  const loadPreferences = useCallback(async () => {
    const data = await getPreferences();
    if (!data) return;
    setPrefs(data);
    setPrefLanguage(data.language || "en");
    setPrefTheme(
      (data.theme as "light" | "dark" | "system") ?? "system",
    );
    setEmailNotifications(data.email_notifications);
    setStudyReminders(data.study_reminders);
  }, [getPreferences]);

  const loadTeachingPreferences = useCallback(async () => {
    setTpLoading(true);
    setTpError("");
    try {
      const res = await apiFetch("/api/student/preferences");
      if (!res.ok) {
        if (res.status === 404) {
          setTpLoading(false);
          return;
        }
        throw new Error("Could not load teaching preferences.");
      }
      const data = await res.json();
      setTpDepth(data.explanation_depth || "standard");
      setTpStyle(data.teaching_style || "step_by_step");
      setTpFormat(data.response_format || "structured_explanations");
      setTpLanguage(data.language || "en");
      setTpPace(data.learning_pace || "normal");
      setTpDifficulty(data.difficulty || "adaptive");
      setTpInteraction(data.teaching_interaction || "explain_then_practice");
    } catch (loadError) {
      setTpError(loadError instanceof Error ? loadError.message : "Could not load teaching preferences.");
    } finally {
      setTpLoading(false);
    }
  }, [apiFetch]);

  const loadAcademicProfile = useCallback(async () => {
    try {
      const res = await apiFetch("/api/student/profile");
      if (!res.ok) {
        if (res.status === 404) return;
        throw new Error("Could not load academic profile.");
      }
      const data = await res.json();
      setAcademicProfile(data as never);
    } catch {
      // Profile may not exist yet; that's OK
    }
  }, [apiFetch]);

  async function updateAcademicProfile() {
    setAcademicProfileSaving(true);
    setAcademicProfileError("");
    setAcademicProfileSaved(false);
    try {
      const res = await apiFetch("/api/student/profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          education_level: academicProfile?.education_level ?? null,
          country: academicProfile?.country ?? null,
          institution_type: academicProfile?.institution_type ?? null,
          institution_name: academicProfile?.institution_name ?? null,
          faculty: academicProfile?.faculty ?? null,
          department: academicProfile?.department ?? null,
          academic_year: academicProfile?.academic_year ?? null,
          subjects: academicProfile?.subjects ?? [],
          academic_interests: academicProfile?.academic_interests ?? [],
          learning_goals_list: academicProfile?.learning_goals_list ?? [],
          learning_difficulties: academicProfile?.learning_difficulties ?? [],
          preferred_teaching_language: academicProfile?.preferred_teaching_language ?? null,
          explanation_preferences: academicProfile?.explanation_preferences ?? [],
          teaching_interaction_pref: academicProfile?.teaching_interaction_pref ?? null,
          daily_study_time: academicProfile?.daily_study_time ?? null,
          study_plan_preference: academicProfile?.study_plan_preference ?? null,
        }),
      });
      if (!res.ok) throw new Error("Could not save academic profile.");
      setAcademicProfileSaved(true);
    } catch (updateError) {
      setAcademicProfileError(updateError instanceof Error ? updateError.message : "Could not save academic profile.");
    } finally {
      setAcademicProfileSaving(false);
    }
  }

  async function handleTeachingPreferencesUpdate(event: React.FormEvent) {
    event.preventDefault();
    setTpSaving(true);
    setTpError("");
    setTpSaved(false);
    try {
      const res = await apiFetch("/api/student/preferences", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          explanation_depth: tpDepth,
          teaching_style: tpStyle,
          response_format: tpFormat,
          language: tpLanguage,
          learning_pace: tpPace,
          difficulty: tpDifficulty,
          teaching_interaction: tpInteraction,
        }),
      });
      if (!res.ok) throw new Error("Could not save teaching preferences.");
      setTpSaved(true);
    } catch (updateError) {
      setTpError(updateError instanceof Error ? updateError.message : "Could not save teaching preferences.");
    } finally {
      setTpSaving(false);
    }
  }

  async function handleTeachingPreferencesReset() {
    setTpSaving(true);
    setTpError("");
    setTpSaved(false);
    try {
      const res = await apiFetch("/api/student/preferences/reset", { method: "POST" });
      if (!res.ok) throw new Error("Could not reset teaching preferences.");
      const data = await res.json();
      setTpDepth(data.explanation_depth || "standard");
      setTpStyle(data.teaching_style || "step_by_step");
      setTpFormat(data.response_format || "structured_explanations");
      setTpLanguage(data.language || "en");
      setTpPace(data.learning_pace || "normal");
      setTpDifficulty(data.difficulty || "adaptive");
      setTpInteraction(data.teaching_interaction || "explain_then_practice");
      setTpSaved(true);
    } catch (resetError) {
      setTpError(resetError instanceof Error ? resetError.message : "Could not reset teaching preferences.");
    } finally {
      setTpSaving(false);
    }
  }

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      const [prefData, onboardingData] = await Promise.all([
        getPreferences(),
        getOnboarding(),
      ]);
      if (cancelled) return;
      if (prefData) {
        setPrefs(prefData);
        setPrefLanguage(prefData.language || "en");
        setPrefTheme(
          (prefData.theme as "light" | "dark" | "system") ?? "system",
        );
        setEmailNotifications(prefData.email_notifications);
        setStudyReminders(prefData.study_reminders);
      }
      if (onboardingData) setOnboarding(onboardingData);
      await loadTeachingPreferences();
      await loadAcademicProfile();
    })();
    return () => {
      cancelled = true;
    };
  }, [getOnboarding, getPreferences, loadTeachingPreferences, loadAcademicProfile, isAuthenticated]);

  async function handleProfileUpdate(event: React.FormEvent) {
    event.preventDefault();
    const name = editName.trim();
    if (!name) {
      setProfileError("Enter your name.");
      return;
    }
    setSavingProfile(true);
    setProfileError("");
    setProfileSaved(false);
    try {
      await updateProfile({ full_name: name });
      setProfileEdit(false);
      setProfileSaved(true);
    } catch (updateError) {
      setProfileError(
        updateError instanceof Error ? updateError.message : "We could not save your profile."
      );
    } finally {
      setSavingProfile(false);
    }
  }

  async function handlePreferencesUpdate(event: React.FormEvent) {
    event.preventDefault();
    setSavingPrefs(true);
    setPrefError("");
    setPrefSaved(false);
    try {
      setTheme(prefTheme);
      await updatePreferences({
        language: prefLanguage,
        theme: prefTheme,
        email_notifications: emailNotifications,
        study_reminders: studyReminders,
      });
      await loadPreferences();
      setPrefSaved(true);
    } catch (updateError) {
      setPrefError(
        updateError instanceof Error ? updateError.message : "We could not save your preferences."
      );
    } finally {
      setSavingPrefs(false);
    }
  }

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="3xl">
          <div className="mb-8 space-y-3 border-b border-border pb-6">
            <Skeleton className="h-4 w-24" />
            <Skeleton className="h-10 w-56" />
            <Skeleton className="h-4 w-80 max-w-full" />
          </div>
          <div className="space-y-5">
            <Skeleton className="h-36 w-full rounded-xl" />
            <Skeleton className="h-48 w-full rounded-xl" />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated || !user) {
    return (
      <Shell>
        <AuthRequired description="This workspace could not finish loading. Retry to reconnect." />
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="3xl">
        <PageHeader
          eyebrow="Account"
          title="Settings"
          description="Manage your account details and the preferences AQVERA uses for study content."
        />

        {profileSaved ? (
          <Alert tone="success" className="mb-6">
            Your profile was saved.
          </Alert>
        ) : null}

        <section aria-labelledby="account-heading" className="rounded-xl border border-border bg-surface p-6 sm:p-8">
          <h2 id="account-heading" className="font-editorial text-xl font-semibold text-ink">
            Account
          </h2>
          <div className="mt-5 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex min-w-0 items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-surface-secondary text-ink">
                  <UserIcon size={20} />
                </span>
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-ink">
                    {user.full_name || "No name set"}
                  </p>
                  <p className="mt-0.5 flex items-center gap-1.5 truncate text-xs text-muted">
                    <MailIcon size={13} />
                    {user.email}
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone={user.is_active ? "neutral" : "warm"}>
                  {user.is_active ? "Active" : "Inactive"}
                </Badge>
                <Badge tone={user.email_verified ? "neutral" : "outline"}>
                  {user.email_verified ? "Email verified" : "Email not verified"}
                </Badge>
              </div>
            </div>
          </div>
        </section>

        <section aria-labelledby="profile-heading" className="mt-6 rounded-xl border border-border bg-surface p-6 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="profile-heading" className="font-editorial text-xl font-semibold text-ink">
              Profile
            </h2>
            {!profileEdit ? (
              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  setEditName(user.full_name || "");
                  setProfileEdit(true);
                }}
              >
                Edit name
              </Button>
            ) : null}
          </div>

          {!profileEdit ? (
            <dl className="mt-5 grid gap-4 sm:grid-cols-2">
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Full name</dt>
                <dd className="mt-1 text-sm text-ink">{user.full_name || "Not set"}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Email</dt>
                <dd className="mt-1 break-all text-sm text-ink">{user.email}</dd>
              </div>
            </dl>
          ) : (
            <form onSubmit={handleProfileUpdate} className="mt-5 space-y-5" noValidate>
              {profileError ? <Alert tone="error">{profileError}</Alert> : null}
              <Field id="profile-name" label="Full name" required>
                {(props) => (
                  <input
                    {...props}
                    data-autofocus
                    value={editName}
                    onChange={(event) => {
                      setEditName(event.target.value);
                      if (profileError) setProfileError("");
                    }}
                    className={inputClasses}
                    autoComplete="name"
                  />
                )}
              </Field>
              <p className="text-xs leading-relaxed text-muted">
                Your email address cannot be changed here. The language used for study content is
                managed under Preferences.
              </p>
              <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => {
                    setProfileEdit(false);
                    setProfileError("");
                    setEditName(user.full_name || "");
                  }}
                  disabled={savingProfile}
                >
                  Cancel
                </Button>
                <Button type="submit" loading={savingProfile}>
                  Save name
                </Button>
              </div>
            </form>
          )}
        </section>

        <section aria-labelledby="preferences-heading" className="mt-6 rounded-xl border border-border bg-surface p-6 sm:p-8">
          <h2 id="preferences-heading" className="font-editorial text-xl font-semibold text-ink">
            Preferences
          </h2>

          {prefs ? (
            <form onSubmit={handlePreferencesUpdate} className="mt-5 space-y-5">
              {prefError ? <Alert tone="error">{prefError}</Alert> : null}
              {prefSaved ? <Alert tone="success">Your preferences were saved.</Alert> : null}
              {prefs.theme === "dark" ? (
                <Alert tone="info">
                  Dark theme is active. You can switch themes using the theme
                  selector in the top navigation or below.
                </Alert>
              ) : null}

              <Field
                id="pref-language"
                label="Interface language"
                hint="Used for the AQVERA interface text and navigation."
              >
                {(props) => (
                  <select
                    {...props}
                    value={prefLanguage}
                    onChange={(event) => {
                      setPrefLanguage(event.target.value);
                      setPrefSaved(false);
                    }}
                    className={inputClasses}
                  >
                    <option value="en">English</option>
                    <option value="ar">العربية (Arabic)</option>
                  </select>
                )}
              </Field>

              <div>
                <label htmlFor="pref-theme" className="block text-sm font-medium text-ink">
                  Theme
                </label>
                <select
                  id="pref-theme"
                  value={prefTheme}
                  onChange={(event) => {
                    setPrefTheme(
                      event.target.value as "light" | "dark" | "system",
                    );
                    setPrefSaved(false);
                  }}
                  className={`${inputClasses} mt-1.5`}
                >
                  <option value="light">Light</option>
                  <option value="dark">Dark</option>
                  <option value="system">System preference</option>
                </select>
                <p id="pref-theme-hint" className="mt-1 text-xs leading-relaxed text-muted">
                  Your theme choice is saved and applied across the platform.
                </p>
              </div>

              <fieldset className="space-y-3">
                <legend className="text-sm font-medium text-ink">Notifications</legend>
                <label className="flex items-start gap-3 text-sm text-ink">
                  <input
                    type="checkbox"
                    checked={emailNotifications}
                    onChange={(event) => {
                      setEmailNotifications(event.target.checked);
                      setPrefSaved(false);
                    }}
                    className="mt-0.5 h-4 w-4 accent-blue"
                  />
                  <span>
                    Email notifications
                    <span className="block text-xs text-muted">
                      Account and study updates by email.
                    </span>
                  </span>
                </label>
                <label className="flex items-start gap-3 text-sm text-ink">
                  <input
                    type="checkbox"
                    checked={studyReminders}
                    onChange={(event) => {
                      setStudyReminders(event.target.checked);
                      setPrefSaved(false);
                    }}
                    className="mt-0.5 h-4 w-4 accent-blue"
                  />
                  <span>
                    Study reminders
                    <span className="block text-xs text-muted">
                      Reminders for reviews and assessments.
                    </span>
                  </span>
                </label>
              </fieldset>

              <div className="border-t border-border pt-5">
                <Button type="submit" loading={savingPrefs}>
                  Save preferences
                </Button>
              </div>
            </form>
          ) : (
            <p className="mt-4 text-sm text-muted">Unable to load preferences right now.</p>
          )}
        </section>

        <section aria-labelledby="teaching-preferences-heading" className="mt-6 rounded-xl border border-border bg-surface p-6 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="teaching-preferences-heading" className="font-editorial text-xl font-semibold text-ink">
              AI tutor preferences
            </h2>
            {tpSaved ? (
              <button
                type="button"
                onClick={handleTeachingPreferencesReset}
                disabled={tpSaving}
                className="text-sm font-medium text-ink underline underline-offset-4 hover:text-ink hover:underline motion-reduce:animate-none"
              >
                Reset to defaults
              </button>
            ) : null}
          </div>

          {tpError ? <Alert tone="error">{tpError}</Alert> : null}
          {tpSaved ? <Alert tone="success">Your teaching preferences were saved.</Alert> : null}

          <p className="mt-0 mb-4 text-sm text-muted">
            These preferences shape how the AI tutor explains concepts. Explicit choices always
            take priority over anything the system infers from your activity.
          </p>

          <form onSubmit={handleTeachingPreferencesUpdate} className="mt-4 space-y-4" noValidate>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Field id="tp-depth" label="Explanation depth" required>
                {(props) => (
                  <select {...props} value={tpDepth} onChange={(e) => setTpDepth(e.target.value)} className={inputClasses}>
                    <option value="simple">Simple</option>
                    <option value="standard">Standard</option>
                    <option value="detailed">Detailed</option>
                    <option value="very_detailed">Very detailed</option>
                  </select>
                )}
              </Field>
              <Field id="tp-style" label="Teaching style" required>
                {(props) => (
                  <select {...props} value={tpStyle} onChange={(e) => setTpStyle(e.target.value)} className={inputClasses}>
                    <option value="step_by_step">Step-by-step</option>
                    <option value="concept_first">Concept first</option>
                    <option value="practical_examples">Practical examples</option>
                    <option value="visual_explanation">Visual explanation</option>
                    <option value="question_based">Question-based</option>
                    <option value="socratic_dialogue">Socratic dialogue</option>
                  </select>
                )}
              </Field>
              <Field id="tp-format" label="Response format" required>
                {(props) => (
                  <select {...props} value={tpFormat} onChange={(e) => setTpFormat(e.target.value)} className={inputClasses}>
                    <option value="short_explanations">Short explanations</option>
                    <option value="structured_explanations">Structured explanations</option>
                    <option value="tables_where_useful">Tables where useful</option>
                    <option value="worked_examples">Worked examples</option>
                    <option value="practice_after_explanations">Practice after explanations</option>
                  </select>
                )}
              </Field>
              <Field id="tp-language" label="Teaching language" required>
                {(props) => (
                  <select {...props} value={tpLanguage} onChange={(e) => setTpLanguage(e.target.value)} className={inputClasses}>
                    <option value="en">English</option>
                    <option value="ar">Arabic</option>
                    <option value="mixed">Mixed Arabic and English</option>
                  </select>
                )}
              </Field>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <Field id="tp-pace" label="Learning pace" required>
                {(props) => (
                  <select {...props} value={tpPace} onChange={(e) => setTpPace(e.target.value)} className={inputClasses}>
                    <option value="slow_and_detailed">Slow and detailed</option>
                    <option value="normal">Normal</option>
                    <option value="fast_revision">Fast revision</option>
                  </select>
                )}
              </Field>
              <Field id="tp-difficulty" label="Difficulty" required>
                {(props) => (
                  <select {...props} value={tpDifficulty} onChange={(e) => setTpDifficulty(e.target.value)} className={inputClasses}>
                    <option value="beginner">Beginner</option>
                    <option value="intermediate">Intermediate</option>
                    <option value="advanced">Advanced</option>
                    <option value="adaptive">Adaptive</option>
                  </select>
                )}
              </Field>
              <Field id="tp-interaction" label="Teaching interaction" required>
                {(props) => (
                  <select {...props} value={tpInteraction} onChange={(e) => setTpInteraction(e.target.value)} className={inputClasses}>
                    <option value="explain_first">Explain first</option>
                    <option value="ask_questions_first">Ask questions first</option>
                    <option value="explain_then_practice">Explain, then practice</option>
                    <option value="test_knowledge_before_explanation">Test knowledge first</option>
                  </select>
                )}
              </Field>
            </div>

            <div className="border-t border-border pt-5 flex flex-col-reverse sm:flex-row sm:justify-end gap-3">
              <Button
                type="button"
                variant="secondary"
                onClick={() => void loadTeachingPreferences()}
                disabled={tpSaving || tpLoading}
              >
                Reload
              </Button>
              <Button type="submit" loading={tpSaving || tpLoading}>
                Save teaching preferences
              </Button>
            </div>
          </form>
        </section>

        <section aria-labelledby="onboarding-heading" className="mt-6 rounded-xl border border-border bg-surface p-6 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="onboarding-heading" className="font-editorial text-xl font-semibold text-ink">
              Getting started
            </h2>
            {onboarding && !onboarding.completed ? (
              <Link
                href="/onboarding"
                className="text-sm font-medium text-ink underline-offset-4 hover:text-ink hover:underline"
              >
                Continue setup
              </Link>
            ) : null}
          </div>

          {onboarding ? (
            <ul className="mt-5 divide-y divide-border">
              {ONBOARDING_STEPS.map((step) => {
                const done = Boolean((onboarding as unknown as Record<string, boolean>)[step.key]);
                return (
                  <li key={step.key} className="flex items-center justify-between gap-4 py-2.5">
                    <span className="text-sm text-ink">{step.label}</span>
                    <span
                      className={`inline-flex items-center gap-1.5 text-xs font-medium ${
                        done ? "text-ink" : "text-muted"
                      }`}
                    >
                      {done ? <CheckCircleIcon size={14} /> : <ClockIcon size={14} />}
                      {done ? "Done" : "Pending"}
                    </span>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="mt-4 text-sm text-muted">Onboarding progress is unavailable right now.</p>
          )}
        </section>

        <section aria-labelledby="academic-profile-heading" className="mt-6 rounded-xl border border-border bg-surface p-6 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="academic-profile-heading" className="font-editorial text-xl font-semibold text-ink">
              Academic profile
            </h2>
            {!academicProfileEdit ? (
              <Button variant="secondary" size="sm" onClick={() => setAcademicProfileEdit(true)}>
                Edit profile
              </Button>
            ) : null}
          </div>

          {academicProfileSaved ? (
            <Alert tone="success" className="mb-4">
              Your academic profile was saved.
            </Alert>
          ) : null}
          {academicProfileError ? <Alert tone="error">{academicProfileError}</Alert> : null}

          {!academicProfileEdit ? (
            <dl className="mt-5 grid gap-4 sm:grid-cols-2">
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Education level</dt>
                <dd className="mt-1 text-sm text-ink">
                  {academicProfile?.education_level ? (
                    <span className="text-ink">{formatTitleCase(academicProfile.education_level)}</span>
                  ) : (
                    <span className="text-muted">Not set</span>
                  )}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Institution</dt>
                <dd className="mt-1 text-sm text-ink">
                  {academicProfile?.institution_name || <span className="text-muted">Not set</span>}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Faculty</dt>
                <dd className="mt-1 text-sm text-ink">{academicProfile?.faculty || <span className="text-muted">Not set</span>}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Department / major</dt>
                <dd className="mt-1 text-sm text-ink">{academicProfile?.department || <span className="text-muted">Not set</span>}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Academic year</dt>
                <dd className="mt-1 text-sm text-ink">
                  {academicProfile?.academic_year ? (
                    <span className="text-ink">{formatTitleCase(academicProfile.academic_year)}</span>
                  ) : (
                    <span className="text-muted">Not set</span>
                  )}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Subjects</dt>
                <dd className="mt-1 text-sm text-ink">
                  {academicProfile?.subjects?.length ? (
                    <span className="text-ink">{academicProfile.subjects.join(", ")}</span>
                  ) : (
                    <span className="text-muted">Not set</span>
                  )}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Academic interests</dt>
                <dd className="mt-1 text-sm text-ink">
                  {academicProfile?.academic_interests?.length ? (
                    <span className="text-ink">{academicProfile.academic_interests.join(", ")}</span>
                  ) : (
                    <span className="text-muted">Not set</span>
                  )}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Learning goals</dt>
                <dd className="mt-1 text-sm text-ink">
                  {academicProfile?.learning_goals_list?.length ? (
                    <span className="text-ink">{academicProfile.learning_goals_list.join(", ")}</span>
                  ) : (
                    <span className="text-muted">Not set</span>
                  )}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Preferred language</dt>
                <dd className="mt-1 text-sm text-ink">{academicProfile?.preferred_teaching_language || <span className="text-muted">Not set</span>}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Daily study time</dt>
                <dd className="mt-1 text-sm text-ink">{academicProfile?.daily_study_time || <span className="text-muted">Not set</span>}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Study plan</dt>
                <dd className="mt-1 text-sm text-ink">{academicProfile?.study_plan_preference || <span className="text-muted">Not set</span>}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-[0.1em] text-muted">Onboarding completed</dt>
                <dd className="mt-1 text-sm text-ink">
                  {academicProfile?.onboarding_completed ? "Yes" : "No"}
                </dd>
              </div>
            </dl>
          ) : (
            <form onSubmit={(e) => { e.preventDefault(); void updateAcademicProfile(); }} className="mt-5 space-y-5" noValidate>
              {academicProfileError ? <Alert tone="error">{academicProfileError}</Alert> : null}

              <Field id="academic-education-level" label="Education level">
                {(props) => (
                  <select {...props} value={academicProfile?.education_level || ""} onChange={(event) => setAcademicProfile((prev) => prev ? { ...prev, education_level: event.target.value } : null)} className={inputClasses}>
                    <option value="">Not specified</option>
                    <option value="school">School student</option>
                    <option value="university">University student</option>
                    <option value="postgraduate">Postgraduate student</option>
                    <option value="independent">Independent learner</option>
                    <option value="other">Other</option>
                  </select>
                )}
              </Field>

              <Field id="academic-country" label="Country (optional)">
                {(props) => (
                  <input {...props} value={academicProfile?.country || ""} onChange={(event) => setAcademicProfile((prev) => prev ? { ...prev, country: event.target.value } : null)} className={inputClasses} placeholder="e.g. Egypt" />
                )}
              </Field>

              <Field id="academic-institution-name" label="Institution name (optional)">
                {(props) => (
                  <input {...props} value={academicProfile?.institution_name || ""} onChange={(event) => setAcademicProfile((prev) => prev ? { ...prev, institution_name: event.target.value } : null)} className={inputClasses} placeholder="e.g. Cairo University" />
                )}
              </Field>

              <Field id="academic-faculty" label="Faculty or school (optional)">
                {(props) => (
                  <input {...props} value={academicProfile?.faculty || ""} onChange={(event) => setAcademicProfile((prev) => prev ? { ...prev, faculty: event.target.value } : null)} className={inputClasses} placeholder="e.g. Faculty of Engineering" />
                )}
              </Field>

              <Field id="academic-department" label="Department / major (optional)">
                {(props) => (
                  <input {...props} value={academicProfile?.department || ""} onChange={(event) => setAcademicProfile((prev) => prev ? { ...prev, department: event.target.value } : null)} className={inputClasses} placeholder="e.g. Computer Science" />
                )}
              </Field>

              <Field id="academic-year" label="Academic year (optional)">
                {(props) => (
                  <select {...props} value={academicProfile?.academic_year || ""} onChange={(event) => setAcademicProfile((prev) => prev ? { ...prev, academic_year: event.target.value } : null)} className={inputClasses}>
                    <option value="">Not specified</option>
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

              <Field id="academic-subjects" label="Subjects or courses (optional)">
                {(props) => (
                  <div className="space-y-2">
                    <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-2">
                      Separate subjects with commas.
                    </p>
                    <div {...props} className="space-y-2">
                      <input
                        value={academicProfile?.subjects.join(", ") || ""}
                        onChange={(event) => {
                          const raw = event.target.value;
                          setAcademicProfile((prev) => prev ? { ...prev, subjects: raw.split(",").map((s) => s.trim()).filter(Boolean) } : null);
                        }}
                        className={inputClasses}
                        placeholder="e.g. Calculus I, Physics 101"
                      />
                    </div>
                  </div>
                )}
              </Field>

              <Field id="academic-interests" label="Academic interests (optional)">
                {(props) => (
                  <div className="space-y-2">
                    <p className="text-xs font-semibold uppercase tracking-[0.1em] text-muted mb-2">
                      Separate interests with commas.
                    </p>
                    <div {...props} className="space-y-2">
                      <input
                        value={academicProfile?.academic_interests.join(", ") || ""}
                        onChange={(event) => {
                          const raw = event.target.value;
                          setAcademicProfile((prev) => prev ? { ...prev, academic_interests: raw.split(",").map((s) => s.trim()).filter(Boolean) } : null);
                        }}
                        className={inputClasses}
                        placeholder="e.g. Mathematics, Physics, Engineering"
                      />
                    </div>
                  </div>
                )}
              </Field>

              <Field id="academic-preferred-language" label="Preferred explanation language">
                {(props) => (
                  <select {...props} value={academicProfile?.preferred_teaching_language || "en"} onChange={(event) => setAcademicProfile((prev) => prev ? { ...prev, preferred_teaching_language: event.target.value } : null)} className={inputClasses}>
                    <option value="en">English</option>
                    <option value="ar">Arabic</option>
                    <option value="mixed">Arabic + English</option>
                    <option value="auto">Automatic adaptation</option>
                  </select>
                )}
              </Field>

              <Field id="academic-daily-study-time" label="Daily study time">
                {(props) => (
                  <select {...props} value={academicProfile?.daily_study_time || ""} onChange={(event) => setAcademicProfile((prev) => prev ? { ...prev, daily_study_time: event.target.value } : null)} className={inputClasses}>
                    <option value="">Not specified</option>
                    <option value="under_30">Under 30 minutes</option>
                    <option value="30_60">30–60 minutes</option>
                    <option value="1_2">1–2 hours</option>
                    <option value="2_4">2–4 hours</option>
                    <option value="over_4">More than 4 hours</option>
                    <option value="variable">Variable</option>
                  </select>
                )}
              </Field>

              <Field id="academic-study-plan" label="Study plan preference">
                {(props) => (
                  <select {...props} value={academicProfile?.study_plan_preference || ""} onChange={(event) => setAcademicProfile((prev) => prev ? { ...prev, study_plan_preference: event.target.value } : null)} className={inputClasses}>
                    <option value="">Not specified</option>
                    <option value="daily">Daily plan</option>
                    <option value="weekly">Weekly plan</option>
                    <option value="none">No study plan</option>
                  </select>
                )}
              </Field>

              <div className="border-t border-border pt-5 flex flex-col-reverse sm:flex-row sm:justify-end gap-3">
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => {
                    setAcademicProfileEdit(false);
                    setAcademicProfileError("");
                    void loadAcademicProfile();
                  }}
                  disabled={academicProfileSaving}
                >
                  Cancel
                </Button>
                <Button type="submit" loading={academicProfileSaving}>
                  Save academic profile
                </Button>
              </div>
            </form>
          )}

          <p className="mt-4 text-xs text-muted">
            Your academic profile personalizes recommendations and AI tutoring. You can update it
            at any time.
          </p>
        </section>

        <section aria-labelledby="session-heading" className="mt-6 rounded-xl border border-border bg-surface p-6 sm:p-8">
          <h2 id="session-heading" className="font-editorial text-xl font-semibold text-ink">
            Session
          </h2>
          <p className="mt-1 text-sm text-muted">
            Signing out removes your session tokens from this browser.
          </p>
          <Button variant="secondary" className="mt-4" onClick={() => void logout()}>
            <LogOutIcon size={16} />
            Sign out
          </Button>
        </section>

        <p className="mt-6 flex items-center gap-2 text-xs text-muted">
          <SettingsIcon size={14} />
          AQVERA stores these preferences with your account.
        </p>
      </PageContainer>
    </Shell>
  );
}
