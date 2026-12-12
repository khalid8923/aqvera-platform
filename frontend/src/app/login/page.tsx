"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { Logo } from "@/components/Logo";
import { Alert } from "@/components/Alert";
import { Button } from "@/components/Button";
import { Field, inputClasses } from "@/components/Field";
import { Skeleton } from "@/components/Skeleton";
import { GoogleLoginButton } from "@/components/GoogleLoginButton";
import { useAuth } from "@/components/AuthContext";

function safeCallbackUrl(value: string | null) {
  if (!value) return "/dashboard";
  if (!value.startsWith("/") || value.startsWith("//")) return "/dashboard";
  return value;
}

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <Shell>
          <div className="mx-auto w-full max-w-md py-16">
            <Skeleton className="h-96 rounded-xl" />
          </div>
        </Shell>
      }
    >
      <LoginForm />
    </Suspense>
  );
}

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const callbackUrl = safeCallbackUrl(searchParams.get("callbackUrl"));
  const { login, completeOnboardingStep } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleDemoLogin() {
    setError("");
    setSubmitting(true);
    try {
      // Demo entry: reuse an existing seeded demo account, skipping the
      // manual credential entry flow. Normal login is untouched.
      await login("secy@example.com", "Secret123!");

      // Complete all onboarding steps so the auth system doesn't redirect
      // to /onboarding instead of /discover. The demo user has no onboarding
      // record, so each step is created and marked complete.
      const onboardingSteps = [
        "welcome_seen",
        "language_selected",
        "interests_selected",
        "first_course_created",
        "first_material_uploaded",
        "tutor_introduced",
      ];
      for (const step of onboardingSteps) {
        try {
          await completeOnboardingStep(step);
        } catch {
          // Step may already be completed; ignore errors.
        }
      }

      router.push("/discover");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo entry failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      router.push(callbackUrl);
    } catch (err) {
      setError(err instanceof Error ? err.message : "We could not sign you in.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Shell>
      <div className="mx-auto w-full max-w-md py-10 sm:py-16">
        <div className="mb-8 flex flex-col items-center text-center">
          <Link
            href="/"
            className="rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue focus-visible:ring-offset-2"
            aria-label="AQVERA home"
          >
            <Logo size={34} />
          </Link>
          <h1 className="mt-6 font-editorial text-3xl font-semibold text-ink">Welcome back</h1>
          <p className="mt-2 text-sm leading-relaxed text-muted">
            Sign in to continue your courses, notes, and study activity.
          </p>
        </div>

        <div className="rounded-xl border border-border bg-white p-6 sm:p-8">
          {error ? (
            <Alert tone="error" title="Sign in failed" className="mb-5">
              {error}
            </Alert>
          ) : null}

          <form onSubmit={handleSubmit} className="space-y-5" noValidate>
            <Field id="login-email" label="Email address" required>
              {(props) => (
                <input
                  {...props}
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => {
                    setEmail(event.target.value);
                    if (error) setError("");
                  }}
                  className={inputClasses}
                  placeholder="you@university.edu"
                />
              )}
            </Field>

            <Field id="login-password" label="Password" required>
              {(props) => (
                <input
                  {...props}
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => {
                    setPassword(event.target.value);
                    if (error) setError("");
                  }}
                  className={inputClasses}
                />
              )}
            </Field>

          <Button type="submit" loading={submitting} className="w-full">
            Sign in
          </Button>

          <Button
            type="button"
            onClick={handleDemoLogin}
            variant="secondary"
            className="w-full"
            disabled={submitting}
          >
            الدخول التجريبي — Demo Entry
          </Button>
          </form>

          <GoogleLoginButton onSuccess={() => router.push(callbackUrl)} />

          <p className="mt-6 border-t border-border pt-5 text-center text-sm text-muted">
            Don&apos;t have an account?{" "}
            <Link
              href="/register"
              className="font-medium text-blue-deep underline-offset-4 hover:text-ink hover:underline"
            >
              Create an account
            </Link>
          </p>
        </div>

        <p className="mt-6 text-center text-xs leading-relaxed text-muted">
          Your courses and study records are private to your account.
        </p>
      </div>
    </Shell>
  );
}
