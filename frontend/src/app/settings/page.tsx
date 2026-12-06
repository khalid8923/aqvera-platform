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
    logout,
  } = useAuth();
  const [prefs, setPrefs] = useState<Preferences | null>(null);
  const [onboarding, setOnboarding] = useState<Onboarding | null>(null);
  const [profileEdit, setProfileEdit] = useState(false);
  const [editName, setEditName] = useState("");
  const [profileError, setProfileError] = useState("");
  const [profileSaved, setProfileSaved] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);
  const [prefLanguage, setPrefLanguage] = useState("en");
  const [emailNotifications, setEmailNotifications] = useState(true);
  const [studyReminders, setStudyReminders] = useState(true);
  const [prefError, setPrefError] = useState("");
  const [prefSaved, setPrefSaved] = useState(false);
  const [savingPrefs, setSavingPrefs] = useState(false);

  const loadPreferences = useCallback(async () => {
    const data = await getPreferences();
    if (!data) return;
    setPrefs(data);
    setPrefLanguage(data.language || "en");
    setEmailNotifications(data.email_notifications);
    setStudyReminders(data.study_reminders);
  }, [getPreferences]);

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
        setEmailNotifications(prefData.email_notifications);
        setStudyReminders(prefData.study_reminders);
      }
      if (onboardingData) setOnboarding(onboardingData);
    })();
    return () => {
      cancelled = true;
    };
  }, [getOnboarding, getPreferences, isAuthenticated]);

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
      await updatePreferences({
        language: prefLanguage,
        theme: "light",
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
        <AuthRequired description="Sign in to manage your account and study preferences." />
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

        <section aria-labelledby="account-heading" className="rounded-xl border border-border bg-white p-6 sm:p-8">
          <h2 id="account-heading" className="font-editorial text-xl font-semibold text-ink">
            Account
          </h2>
          <div className="mt-5 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex min-w-0 items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white/25 text-ink">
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

        <section aria-labelledby="profile-heading" className="mt-6 rounded-xl border border-border bg-white p-6 sm:p-8">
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

        <section aria-labelledby="preferences-heading" className="mt-6 rounded-xl border border-border bg-white p-6 sm:p-8">
          <h2 id="preferences-heading" className="font-editorial text-xl font-semibold text-ink">
            Preferences
          </h2>

          {prefs ? (
            <form onSubmit={handlePreferencesUpdate} className="mt-5 space-y-5">
              {prefError ? <Alert tone="error">{prefError}</Alert> : null}
              {prefSaved ? <Alert tone="success">Your preferences were saved.</Alert> : null}
              {prefs.theme === "dark" ? (
                <Alert tone="info" title="Dark theme is not available yet">
                  A dark theme was saved previously, but the interface does not support it yet.
                  Saving these preferences will return the interface to the light theme.
                </Alert>
              ) : null}

              <Field
                id="pref-language"
                label="Study content language"
                hint="Used for AI explanations and generated study content. Interface translation is not available yet."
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
                    <option value="ar">Arabic</option>
                  </select>
                )}
              </Field>

              <div>
                <label htmlFor="pref-theme" className="block text-sm font-medium text-ink">
                  Theme
                </label>
                <select
                  id="pref-theme"
                  value="light"
                  disabled
                  aria-describedby="pref-theme-hint"
                  className={`${inputClasses} mt-1.5`}
                >
                  <option value="light">Light (default)</option>
                </select>
                <p id="pref-theme-hint" className="mt-1 text-xs leading-relaxed text-muted">
                  Dark theme is not implemented yet. It is shown as unavailable instead of
                  pretending to work.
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

        <section aria-labelledby="onboarding-heading" className="mt-6 rounded-xl border border-border bg-white p-6 sm:p-8">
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

        <section aria-labelledby="session-heading" className="mt-6 rounded-xl border border-border bg-white p-6 sm:p-8">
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
