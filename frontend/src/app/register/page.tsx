"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { Logo } from "@/components/Logo";
import { Alert } from "@/components/Alert";
import { Button } from "@/components/Button";
import { Field, inputClasses } from "@/components/Field";
import { GoogleLoginButton } from "@/components/GoogleLoginButton";
import { useAuth } from "@/components/AuthContext";

interface FieldErrors {
  fullName?: string;
  email?: string;
  password?: string;
  confirmPassword?: string;
}

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function validate(): FieldErrors {
    const errors: FieldErrors = {};
    if (!fullName.trim()) {
      errors.fullName = "Enter your name so your workspace can address you.";
    }
    if (!email.trim()) {
      errors.email = "Enter your email address.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      errors.email = "Enter a valid email address.";
    }
    if (!password) {
      errors.password = "Choose a password.";
    } else if (password.length < 8) {
      errors.password = "Use at least 8 characters.";
    }
    if (!confirmPassword) {
      errors.confirmPassword = "Confirm your password.";
    } else if (password !== confirmPassword) {
      errors.confirmPassword = "The passwords do not match.";
    }
    return errors;
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const errors = validate();
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) {
      setError("");
      return;
    }
    setError("");
    setSubmitting(true);
    try {
      await register(email.trim(), password, fullName.trim() || undefined);
      router.push("/onboarding");
    } catch (err) {
      setError(err instanceof Error ? err.message : "We could not create your account.");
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
          <h1 className="mt-6 font-editorial text-3xl font-semibold text-ink">
            Create your account
          </h1>
          <p className="mt-2 text-sm leading-relaxed text-muted">
            Set up a private workspace for your courses, materials, and study tools.
          </p>
        </div>

        <div className="rounded-xl border border-border bg-white p-6 sm:p-8">
          {error ? (
            <Alert tone="error" title="Account not created" className="mb-5">
              {error}
            </Alert>
          ) : null}

          <form onSubmit={handleSubmit} className="space-y-5" noValidate>
            <Field id="register-name" label="Full name" required error={fieldErrors.fullName}>
              {(props) => (
                <input
                  {...props}
                  type="text"
                  autoComplete="name"
                  value={fullName}
                  onChange={(event) => {
                    setFullName(event.target.value);
                    if (fieldErrors.fullName) {
                      setFieldErrors((current) => ({ ...current, fullName: undefined }));
                    }
                  }}
                  className={inputClasses}
                  placeholder="Alex Rivera"
                />
              )}
            </Field>

            <Field id="register-email" label="Email address" required error={fieldErrors.email}>
              {(props) => (
                <input
                  {...props}
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => {
                    setEmail(event.target.value);
                    if (fieldErrors.email) {
                      setFieldErrors((current) => ({ ...current, email: undefined }));
                    }
                  }}
                  className={inputClasses}
                  placeholder="you@university.edu"
                />
              )}
            </Field>

            <Field
              id="register-password"
              label="Password"
              required
              hint="At least 8 characters."
              error={fieldErrors.password}
            >
              {(props) => (
                <input
                  {...props}
                  type="password"
                  autoComplete="new-password"
                  value={password}
                  onChange={(event) => {
                    setPassword(event.target.value);
                    if (fieldErrors.password) {
                      setFieldErrors((current) => ({ ...current, password: undefined }));
                    }
                  }}
                  className={inputClasses}
                />
              )}
            </Field>

            <Field
              id="register-confirm-password"
              label="Confirm password"
              required
              error={fieldErrors.confirmPassword}
            >
              {(props) => (
                <input
                  {...props}
                  type="password"
                  autoComplete="new-password"
                  value={confirmPassword}
                  onChange={(event) => {
                    setConfirmPassword(event.target.value);
                    if (fieldErrors.confirmPassword) {
                      setFieldErrors((current) => ({ ...current, confirmPassword: undefined }));
                    }
                  }}
                  className={inputClasses}
                />
              )}
            </Field>

            <Button type="submit" loading={submitting} className="w-full">
              Create account
            </Button>
          </form>

          <GoogleLoginButton onSuccess={() => router.push("/onboarding")} />

          <p className="mt-6 border-t border-border pt-5 text-center text-sm text-muted">
            Already have an account?{" "}
            <Link
              href="/login"
              className="font-medium text-blue-deep underline-offset-4 hover:text-ink hover:underline"
            >
              Sign in
            </Link>
          </p>
        </div>

        <p className="mt-6 text-center text-xs leading-relaxed text-muted">
          Next, a short setup will help you create your first course.
        </p>
      </div>
    </Shell>
  );
}
