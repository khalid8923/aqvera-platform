"use client";

import { useEffect, useRef, useState } from "react";
import { Spinner } from "@/components/Spinner";
import { useAuth } from "@/components/AuthContext";

const GSI_CLIENT_SCRIPT = "https://accounts.google.com/gsi/client";
const SCRIPT_ID = "aqvera-gsi-client";

interface GoogleId {
  initialize: (config: {
    client_id: string;
    callback: (response: { credential: string }) => void;
  }) => void;
  renderButton: (element: Element, options: Record<string, unknown>) => void;
  prompt?: () => void;
}

interface GoogleAccounts {
  id?: GoogleId;
}

interface WindowGoogle {
  google?: { accounts?: GoogleAccounts };
}

interface GoogleLoginButtonProps {
  /** Called after a successful Google sign-in (e.g. redirect to callback URL). */
  onSuccess?: () => void;
}

/**
 * "Continue with Google" button.
 *
 * Only renders when Google OAuth is enabled on the backend
 * (GET /api/auth/google/config returns enabled:true). The Google client
 * secret is never handled by the frontend; only the public client ID is used
 * to initialize the Google Identity Services client, which returns an ID token
 * that the backend verifies and exchanges for AQVERA session tokens.
 */
export function GoogleLoginButton({ onSuccess }: GoogleLoginButtonProps = {}) {
  const { loginWithGoogle } = useAuth();
  const [config, setConfig] = useState<{ enabled: boolean; client_id: string | null } | null>(
    null
  );
  const [scriptReady, setScriptReady] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const clientIdRef = useRef<string | null>(null);
  const onSuccessRef = useRef(onSuccess);
  const loginWithGoogleRef = useRef(loginWithGoogle);
  useEffect(() => {
    onSuccessRef.current = onSuccess;
  }, [onSuccess]);
  useEffect(() => {
    loginWithGoogleRef.current = loginWithGoogle;
  }, [loginWithGoogle]);

  // Fetch OAuth config from the backend to decide whether to render.
  useEffect(() => {
    let cancelled = false;
    fetch("/api/auth/google/config")
      .then(async (res) => {
        if (!res.ok) return;
        const data = (await res.json()) as {
          enabled?: boolean;
          client_id?: string | null;
        };
        if (!cancelled) {
          setConfig({ enabled: !!data.enabled, client_id: data.client_id ?? null });
        }
      })
      .catch(() => {
        if (!cancelled) setConfig({ enabled: false, client_id: null });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Load the Google Identity Services client script when enabled.
  useEffect(() => {
    if (!config?.enabled || !config.client_id || scriptReady || !containerRef.current) return;
    clientIdRef.current = config.client_id;

    let script = document.getElementById(SCRIPT_ID) as HTMLScriptElement | null;
    if (!script) {
      script = document.createElement("script");
      script.id = SCRIPT_ID;
      script.src = GSI_CLIENT_SCRIPT;
      script.async = true;
      document.head.appendChild(script);
    }
    script.onload = () => setScriptReady(true);
    script.onerror = () => setError("Unable to load the Google sign-in service.");
  }, [config?.enabled, config?.client_id, scriptReady]);

  // Initialize GSI and render the "Continue with Google" button.
  useEffect(() => {
    if (!scriptReady || !clientIdRef.current || !containerRef.current) return;
    const g = (window as unknown as WindowGoogle).google;
    if (!g?.accounts?.id) return;
    g.accounts.id.initialize({
      client_id: clientIdRef.current,
      callback: (response: { credential: string }) => {
        setError(null);
        loginWithGoogleRef.current(response.credential)
          .then(() => {
            onSuccessRef.current?.();
          })
          .catch((err: Error) => {
            setError(err.message || "Google sign-in failed. Please try again.");
          });
      },
    });
    g.accounts.id.renderButton(containerRef.current, {
      theme: "outline",
      size: "large",
      width: "100%",
      logo_alignment: "center",
    });
    g.accounts.id.prompt?.();
  }, [scriptReady]);

  if (!config) return null;
  if (!config.enabled) return null;

  return (
    <section className="w-full space-y-3">
      {error ? (
        <div role="alert" className="flex items-start gap-3 rounded-lg border border-orange/40 bg-orange-light/60 p-3 text-sm">
          <span className="mt-0.5 shrink-0" aria-hidden="true">!</span>
          <div className="min-w-0 text-ink">{error}</div>
        </div>
      ) : null}
      {!scriptReady ? (
        <div className="flex h-24 items-center justify-center">
          <Spinner size="sm" />
        </div>
      ) : null}
      <div ref={containerRef} className="w-full" aria-label="Continue with Google" />
    </section>
  );
}
