"use client";

import { useState, useEffect, useCallback, useRef, createContext, useContext, ReactNode } from "react";

interface User {
  id: number;
  email: string;
  full_name: string | null;
  is_active: boolean;
  email_verified: boolean;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  isGuest: boolean;
  sessionError: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName?: string) => Promise<void>;
  loginWithGoogle: (credential: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  updateProfile: (data: { full_name?: string; language?: string }) => Promise<void>;
  getPreferences: () => Promise<{ language: string; theme: string; email_notifications: boolean; study_reminders: boolean } | null>;
  updatePreferences: (data: { language?: string; theme?: string; email_notifications?: boolean; study_reminders?: boolean }) => Promise<void>;
  getOnboarding: () => Promise<{ welcome_seen: boolean; language_selected: boolean; interests_selected: boolean; first_course_created: boolean; first_material_uploaded: boolean; tutor_introduced: boolean; completed: boolean } | null>;
  completeOnboardingStep: (step: string) => Promise<void>;
  apiFetch: (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>;
  retryDemoSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | null>(null);

const TOKEN_KEY = "aqvera_access_token";
const REFRESH_TOKEN_KEY = "aqvera_refresh_token";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "";

function resolveApiUrl(input: string): string {
  if (input.startsWith("http://") || input.startsWith("https://")) {
    return input;
  }
  return `${API_BASE_URL}${input}`;
}

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

function withCredentials(init: RequestInit = {}): RequestInit {
  return { ...init, credentials: init.credentials ?? "include" };
}

function isDemoSessionRequest(input: RequestInfo | URL): boolean {
  const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
  return url.includes("/api/auth/demo-session") || url.includes("/api/auth/guest-session");
}

/**
 * AUTH_DISABLED_TEMPORARILY
 * ==========================
 * The original registered-user authentication implementation is preserved.
 * Until demonstration mode is switched off, the student experience bootstraps
 * an isolated anonymous demo session through an HttpOnly cookie instead of
 * requiring login or account creation.
 *
 * Important properties:
 * 1. No shared global guest identity: every browser gets its own cookie-bound
 *    demo user and can only read its own rows.
 * 2. The cookie is opaque, HttpOnly, and lasts across refreshes/browser restarts.
 * 3. Registered-user bearer authentication still works and takes precedence.
 * 4. Admin and account-management endpoints remain protected on the backend.
 */

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isGuest, setIsGuest] = useState<boolean>(true);
  const [isLoading, setIsLoading] = useState(true);
  const [sessionError, setSessionError] = useState<string | null>(null);
  const demoBootstrapRef = useRef<Promise<User | null> | null>(null);
  const tokenRef = useRef<string | null>(null);

  useEffect(() => {
    tokenRef.current = token;
  }, [token]);

  const loadDemoSession = useCallback(async (): Promise<User | null> => {
    if (demoBootstrapRef.current) return demoBootstrapRef.current;

    const promise = (async () => {
      const sessionRes = await fetch(resolveApiUrl("/api/auth/demo-session"), {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
      });
      if (!sessionRes.ok) {
        throw new Error(
          sessionRes.status >= 500
            ? "The demonstration workspace could not be reached."
            : "The demonstration session could not be created.",
        );
      }

      const profileRes = await fetch(resolveApiUrl("/api/auth/profile"), {
        credentials: "include",
      });
      if (!profileRes.ok) {
        throw new Error("The demonstration workspace could not be loaded.");
      }
      const profile = (await profileRes.json()) as User;
      tokenRef.current = null;
      setUser(profile);
      setToken(null);
      setIsGuest(true);
      setSessionError(null);
      return profile;
    })().finally(() => {
      demoBootstrapRef.current = null;
    });

    demoBootstrapRef.current = promise;
    return promise;
  }, []);

  // AUTH_DISABLED_TEMPORARILY: no forced login redirect. The workspace is
  // prepared automatically before student-facing pages render.
  useEffect(() => {
    let cancelled = false;

    async function initAuth() {
      const currentToken = getToken();
      if (currentToken) {
        try {
          const res = await fetch(resolveApiUrl("/api/auth/profile"), {
            credentials: "include",
            headers: { Authorization: `Bearer ${currentToken}` },
          });
          if (res.ok) {
            const data = (await res.json()) as User;
            if (!cancelled) {
              tokenRef.current = currentToken;
              setUser(data);
              setToken(currentToken);
              setIsGuest(false);
              setSessionError(null);
              setIsLoading(false);
            }
            return;
          }
          clearTokens();
        } catch {
          // Fall through to the anonymous demonstration workspace.
        }
      }

      try {
        await loadDemoSession();
        if (!cancelled) setIsLoading(false);
      } catch (error) {
        if (!cancelled) {
          setSessionError(
            error instanceof Error
              ? error.message
              : "The demonstration workspace could not be created.",
          );
          setIsGuest(false);
          setIsLoading(false);
        }
      }
    }

    void initAuth();
    return () => {
      cancelled = true;
    };
  }, [loadDemoSession]);

  // AUTH_DISABLED_TEMPORARILY: demo workspaces never redirect to onboarding.
  // The original onboarding redirect remains in the registered-user flow on
  // the backend; it is intentionally not invoked while demo mode is active.

  const apiFetch = useCallback(
    async (input: RequestInfo | URL, init: RequestInit = {}) => {
      const buildInit = (authToken: string | null): RequestInit => {
        const headers = new Headers(init.headers);
        if (authToken) {
          headers.set("Authorization", `Bearer ${authToken}`);
        } else {
          headers.delete("Authorization");
        }
        return withCredentials({ ...init, headers });
      };

      const resolvedInput = typeof input === "string" ? resolveApiUrl(input) : input;
      let response = await fetch(resolvedInput, buildInit(tokenRef.current));

      // A demo session can expire after long inactivity. Recover it once and
      // replay the request instead of showing an account-required screen.
      if (
        response.status === 401 &&
        !tokenRef.current &&
        !isDemoSessionRequest(input)
      ) {
        try {
          const profile = await loadDemoSession();
          if (profile) {
            response = await fetch(resolvedInput, buildInit(null));
          }
        } catch {
          // Keep the original 401 response; the UI reports the failure.
        }
      }
      return response;
    },
    [loadDemoSession],
  );

  const retryDemoSession = useCallback(async () => {
    setIsLoading(true);
    setSessionError(null);
    try {
      await loadDemoSession();
      setIsLoading(false);
    } catch (error) {
      setSessionError(
        error instanceof Error ? error.message : "The demonstration workspace could not be created.",
      );
      setIsLoading(false);
    }
  }, [loadDemoSession]);

  const fetchUserProfile = useCallback(async () => {
    const currentToken = getToken();
    if (!currentToken) {
      await retryDemoSession();
      return;
    }
    const res = await fetch(resolveApiUrl("/api/auth/profile"), {
      credentials: "include",
      headers: { Authorization: `Bearer ${currentToken}` },
    });
    if (res.ok) {
      const data = (await res.json()) as User;
      setUser(data);
    } else {
      clearTokens();
      setToken(null);
      setUser(null);
      setIsGuest(true);
    }
  }, [retryDemoSession]);

  // AUTH_DISABLED_TEMPORARILY: login form is not exposed in demo mode.
  const login = useCallback(
    async (_email: string, _password: string) => {
      console.log("[AUTH_DISABLED_TEMPORARILY] Login form disabled - demo mode active");
      return;
    },
    []
  );

  // AUTH_DISABLED_TEMPORARILY: Google sign-in is not exposed in demo mode.
  const loginWithGoogle = useCallback(
    async (_credential: string) => {
      console.log("[AUTH_DISABLED_TEMPORARILY] Google login disabled - demo mode active");
      return;
    },
    []
  );

  // AUTH_DISABLED_TEMPORARILY: registration is not exposed in demo mode.
  const register = useCallback(
    async (_email: string, _password: string, _fullName?: string) => {
      console.log("[AUTH_DISABLED_TEMPORARILY] Registration disabled - demo mode active");
      return;
    },
    []
  );

  // AUTH_DISABLED_TEMPORARILY: ending a demo workspace starts a new isolated
  // workspace instead of exposing a sign-in form.
  const logout = useCallback(async () => {
    try {
      if (isGuest) {
        await fetch(resolveApiUrl("/api/auth/demo-session"), {
          method: "DELETE",
          credentials: "include",
        });
      } else {
        await fetch(resolveApiUrl("/api/auth/logout"), {
          method: "POST",
          credentials: "include",
        });
      }
    } catch {
      // A failed revoke must not strand the visitor on an empty screen.
    }
    clearTokens();
    tokenRef.current = null;
    setToken(null);
    setUser(null);
    setIsGuest(true);
    setIsLoading(true);
    await retryDemoSession();
  }, [isGuest, retryDemoSession]);

  const updateProfile = useCallback(
    async (data: { full_name?: string; language?: string }) => {
      const res = await apiFetch("/api/auth/profile", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      if (!res.ok) {
        throw new Error("Could not update the demonstration profile.");
      }
      const updated = (await res.json()) as User;
      setUser(updated);
    },
    [apiFetch],
  );

  const getPreferences = useCallback(async () => {
    const res = await apiFetch("/api/auth/preferences");
    if (!res.ok) return null;
    return res.json();
  }, [apiFetch]);

  const updatePreferences = useCallback(
    async (data: { language?: string; theme?: string; email_notifications?: boolean; study_reminders?: boolean }) => {
      await apiFetch("/api/auth/preferences", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
    },
    [apiFetch],
  );

  const getOnboarding = useCallback(async () => {
    const res = await apiFetch("/api/auth/onboarding");
    if (!res.ok) return null;
    const data = await res.json();
    return {
      welcome_seen: Boolean(data.welcome_seen),
      language_selected: Boolean(data.language_selected),
      interests_selected: Boolean(data.interests_selected),
      first_course_created: Boolean(data.first_course_created),
      first_material_uploaded: Boolean(data.first_material_uploaded),
      tutor_introduced: Boolean(data.tutor_introduced),
      completed: Boolean(data.completed),
    };
  }, [apiFetch]);

  const completeOnboardingStep = useCallback(async (step: string) => {
    await apiFetch(`/api/auth/onboarding/${step}`, { method: "POST" });
  }, [apiFetch]);

  const ctx: AuthContextType = {
    user,
    token,
    isLoading,
    // AUTH_DISABLED_TEMPORARILY: the demo session is a real, isolated identity.
    isAuthenticated: Boolean(user),
    isGuest,
    sessionError,
    login,
    register,
    loginWithGoogle,
    logout,
    refresh: fetchUserProfile,
    updateProfile,
    getPreferences,
    updatePreferences,
    getOnboarding,
    completeOnboardingStep,
    apiFetch,
    retryDemoSession,
  };

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background px-6 text-ink">
        <div className="w-full max-w-sm text-center" role="status" aria-live="polite">
          <div className="mx-auto mb-5 h-10 w-10 animate-spin rounded-full border-2 border-border border-t-blue motion-reduce:animate-none" />
          <p className="text-sm font-medium">Preparing your workspace</p>
          <p className="mt-1 text-xs text-muted">
            Setting up a private learning space for this browser.
          </p>
        </div>
      </div>
    );
  }

  if (sessionError) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background px-6 text-ink">
        <div className="w-full max-w-md rounded-xl border border-border bg-surface p-6 text-center">
          <h1 className="font-editorial text-xl font-semibold">Workspace unavailable</h1>
          <p className="mt-2 text-sm text-muted">{sessionError}</p>
          <button
            type="button"
            onClick={() => void retryDemoSession()}
            className="mt-6 inline-flex min-h-11 items-center justify-center rounded-md bg-blue-fill px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-fill-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue focus-visible:ring-offset-2 focus-visible:ring-offset-background"
          >
            Try again
          </button>
        </div>
      </div>
    );
  }

  return (
    <AuthContext.Provider value={ctx}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
