"use client";

import { useState, useEffect, useCallback, useRef, createContext, useContext, ReactNode } from "react";
import { useRouter, usePathname } from "next/navigation";
import { extractErrorMessage } from "@/lib/error-utils";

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

function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

function setTokens(accessToken: string, refreshToken: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem(TOKEN_KEY, accessToken);
  localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
}

function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

/**
 * AUTH_DISABLED_TEMPORARILY
 * ==========================
 * نظام المصادقة معطل مؤقتًا بناءً على طلب المستخدم.
 * المنصة تعمل الآن في وضع Guest دائم - لا يفرض تسجيل الدخول على أي صفحة.
 * يتم الاحتفاظ بكل كود المصادقة الأصلي معطلاً باستخدام تعليقات AUTH_DISABLED_TEMPORARILY
 * لإمكانية إعادة تفعيله مستقبلًا بسهولة.
 *
 * التغييرات الرئيسية:
 * 1. isAuthenticated يعود true دائمًا (الضيف يُعامل كمستخدم مصادق للدخول للصفحات)
 * 2. isGuest يعود true دائمًا ما لم يسجل المستخدم دخولاً حقيقياً
 * 3. تم إزالة كل Route Guard أو Redirect يمنع فتح الصفحات بدون تسجيل دخول
 * 4. الدوال login, register, logout، إلخ، ما زالت موجودة ولكنها معطلة (لا تفعل شيئًا)')
 * 5. apiFetch لا يضيف Authorization header ما لم يكن هناك توكن حقيقي
 */

export function AuthProvider({ children }: { children: ReactNode }) {
  // AUTH_DISABLED_TEMPORARILY:guest هو Guest دائم
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isGuest, setIsGuest] = useState<boolean>(true);
  const [isLoading, setIsLoading] = useState(false);
  const router = useRouter();
  const pathname = usePathname();
  const onboardingRedirectDone = useRef(false);

  // AUTH_DISABLED_TEMPORARILY: apiFetch معطل - لا يضيف توكن مصادقة
  // التوكن يُ gửi فقط إذا كان موجودًا في localStorage (تسجيل دخول حقيقي)
  const apiFetch = useCallback(
    async (input: RequestInfo | URL, init: RequestInit = {}) => {
      const headers: Record<string, string> = {};
      if (init.headers) {
        if (init.headers instanceof Headers) {
          init.headers.forEach((val, key) => {
            headers[key] = val;
          });
        } else if (Array.isArray(init.headers)) {
          init.headers.forEach(([k, v]) => {
            headers[k] = v;
          });
        } else {
          Object.assign(headers, init.headers);
        }
      }
      if (token) {
        headers["Authorization"] = `Bearer ${token}`;
      }
      const resolvedInput = typeof input === "string" ? resolveApiUrl(input) : input;
      return fetch(resolvedInput, { ...init, headers });
    },
    [token]
  );

  // AUTH_DISABLED_TEMPORARILY: لا يوجد Redirect إلى Onboarding للضيوف
  const maybeRedirectToOnboarding = useCallback(async () => {
    // guests لا يُعاد توجيههم إلى Onboarding
    if (isGuest) {
      onboardingRedirectDone.current = true;
      return;
    }
    const exempt = ["/onboarding", "/login", "/register", "/settings"];
    if (exempt.includes(pathname)) {
      onboardingRedirectDone.current = true;
      return;
    }
    try {
      const res = await apiFetch("/api/student/onboarding/status");
      onboardingRedirectDone.current = true;
      if (!res.ok) return;
      const data = await res.json();
      if (data.onboarding_completed === false) {
        router.push("/onboarding");
      }
    } catch {
      onboardingRedirectDone.current = true;
    }
  }, [apiFetch, pathname, router, isGuest]);

  // AUTH_DISABLED_TEMPORARILY: initAuth لا يفرض مصادقة - يعمل في وضع Guest مباشرة
  useEffect(() => {
    let cancelled = false;
    async function initAuth() {
      const currentToken = getToken();
      if (!currentToken) {
        // لا توكن = Guest دائم، لا يوجد خطأ، لا يوجد Redirect
        if (!cancelled) {
          setToken(null);
          setUser(null);
          setIsGuest(true);
          setIsLoading(false);
        }
        return;
      }
      if (!cancelled) {
        setToken(currentToken);
        setIsGuest(false);
      }
      try {
        const res = await fetch(resolveApiUrl("/api/auth/profile"), {
          headers: { Authorization: `Bearer ${currentToken}` },
        });
        if (res.ok) {
          const data = await res.json();
          if (!cancelled) {
            setUser(data);
            await maybeRedirectToOnboarding();
          }
        } else {
          clearTokens();
          if (!cancelled) {
            setToken(null);
            setUser(null);
            setIsGuest(true);
          }
        }
      } catch {
        if (!cancelled) {
          setUser(null);
          setIsGuest(true);
        }
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }
    void initAuth();
    return () => {
      cancelled = true;
    };
  }, [maybeRedirectToOnboarding]);

  const fetchUserProfile = useCallback(async () => {
    const currentToken = getToken();
    if (!currentToken) return;
    const res = await fetch(resolveApiUrl("/api/auth/profile"), {
      headers: { Authorization: `Bearer ${currentToken}` },
    });
    if (res.ok) {
      const data = await res.json();
      setUser(data);
    } else {
      clearTokens();
      setToken(null);
      setUser(null);
      setIsGuest(true);
    }
  }, []);

  // AUTH_DISABLED_TEMPORARILY: login معطل - لا يفرض مصادقة
  const login = useCallback(
    async (_email: string, _password: string) => {
      // تسجيل الدخول معطل مؤقتًا. يتم الاحتفاظ بالدالة للتوافق المستقبلي.
      // يمكن إعادة تفعيلها بسهولة بإزالة تعليق AUTH_DISABLED_TEMPORARILY.
      console.log("[AUTH_DISABLED_TEMPORARILY] Login disabled - guest mode active");
      return;
    },
    []
  );

  // AUTH_DISABLED_TEMPORARILY: loginWithGoogle معطل
  const loginWithGoogle = useCallback(
    async (_credential: string) => {
      console.log("[AUTH_DISABLED_TEMPORARILY] Google login disabled - guest mode active");
      return;
    },
    []
  );

  // AUTH_DISABLED_TEMPORARILY: register معطل
  const register = useCallback(
    async (_email: string, _password: string, _fullName?: string) => {
      console.log("[AUTH_DISABLED_TEMPORARILY] Registration disabled - guest mode active");
      return;
    },
    []
  );

  // AUTH_DISABLED_TEMPORARILY: logout معطل (لا يوجد تسجيل دخول للإلغاء)
  const logout = useCallback(async () => {
    console.log("[AUTH_DISABLED_TEMPORARILY] Logout disabled - guest mode active");
    clearTokens();
    setToken(null);
    setUser(null);
    setIsGuest(true);
    setIsLoading(false);
  }, []);

  const updateProfile = useCallback(
    async (_data: { full_name?: string; language?: string }) => {
      console.log("[AUTH_DISABLED_TEMPORARILY] Profile update disabled - guest mode active");
      return;
    },
    []
  );

  const getPreferences = useCallback(async () => {
    console.log("[AUTH_DISABLED_TEMPORARILY] Get preferences disabled - guest mode active");
    return null;
  }, []);

  const updatePreferences = useCallback(
    async (_data: { language?: string; theme?: string; email_notifications?: boolean; study_reminders?: boolean }) => {
      console.log("[AUTH_DISABLED_TEMPORARILY] Update preferences disabled - guest mode active");
      return;
    },
    []
  );

  const getOnboarding = useCallback(async () => {
    console.log("[AUTH_DISABLED_TEMPORARILY] Get onboarding disabled - guest mode active");
    return null;
  }, []);

  const completeOnboardingStep = useCallback(async (_step: string) => {
    console.log("[AUTH_DISABLED_TEMPORARILY] Complete onboarding disabled - guest mode active");
    return;
  }, []);

  const ctx: AuthContextType = {
    user,
    token,
    isLoading,
    // AUTH_DISABLED_TEMPORARILY:guest يُعامل كمستخدم مصادق للدخول للصفحات
    isAuthenticated: true,
    isGuest,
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
  };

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
