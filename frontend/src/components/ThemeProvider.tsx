"use client";

import React, {
  useCallback,
  useEffect,
  useRef,
  useSyncExternalStore,
} from "react";
import { useAuth } from "@/components/AuthContext";

export type Theme = "light" | "dark" | "system";

const THEME_STORAGE_KEY = "aqvera_ui_theme";
const THEME_EVENT = "aqvera-theme-change";
const DARK_QUERY = "(prefers-color-scheme: dark)";

function isTheme(value: string | null): value is Theme {
  return value === "light" || value === "dark" || value === "system";
}

function getStoredTheme(): Theme {
  if (typeof window === "undefined") return "system";
  const stored = localStorage.getItem(THEME_STORAGE_KEY);
  return isTheme(stored) ? stored : "system";
}

function storeTheme(theme: Theme): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(THEME_STORAGE_KEY, theme);
  window.dispatchEvent(new Event(THEME_EVENT));
}

function subscribeTheme(callback: () => void): () => void {
  window.addEventListener("storage", callback);
  window.addEventListener(THEME_EVENT, callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener(THEME_EVENT, callback);
  };
}

function getThemeServerSnapshot(): Theme {
  return "system";
}

function subscribeSystemDark(callback: () => void): () => void {
  const media = window.matchMedia(DARK_QUERY);
  media.addEventListener("change", callback);
  return () => media.removeEventListener("change", callback);
}

function getSystemDark(): boolean {
  if (typeof window === "undefined") return false;
  return window.matchMedia(DARK_QUERY).matches;
}

function getSystemDarkServerSnapshot(): boolean {
  return false;
}

function resolveTheme(theme: Theme, systemDark: boolean): "light" | "dark" {
  if (theme === "system") return systemDark ? "dark" : "light";
  return theme;
}

function applyTheme(resolved: "light" | "dark"): void {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  root.classList.toggle("dark", resolved === "dark");
  root.style.colorScheme = resolved;
}

interface ThemeContextValue {
  theme: "light" | "dark";
  preference: Theme;
  setTheme: (theme: Theme) => void;
}

const ThemeContext = React.createContext<ThemeContextValue | null>(null);

interface ThemeProviderProps {
  children: React.ReactNode;
}

export function ThemeProvider({ children }: ThemeProviderProps) {
  const { getPreferences, updatePreferences } = useAuth();
  const storedTheme = useSyncExternalStore(
    subscribeTheme,
    getStoredTheme,
    getThemeServerSnapshot,
  );
  const systemDark = useSyncExternalStore(
    subscribeSystemDark,
    getSystemDark,
    getSystemDarkServerSnapshot,
  );
  const resolvedTheme = resolveTheme(storedTheme, systemDark);
  const prefsLoadedRef = useRef(false);

  const setTheme = useCallback(
    (next: Theme) => {
      storeTheme(next);
      void updatePreferences({ theme: next }).catch(() => {
        // A failed preference write must not block the local appearance change.
      });
    },
    [updatePreferences],
  );

  // The inline script in the root layout already applied the correct class
  // before paint; this effect keeps it in sync after user or OS changes.
  useEffect(() => {
    applyTheme(resolvedTheme);
  }, [resolvedTheme]);

  // Adopt the account preference only when this browser has no explicit local
  // choice yet, so a visitor's selection is never overwritten on refresh.
  useEffect(() => {
    if (prefsLoadedRef.current) return;
    prefsLoadedRef.current = true;
    if (isTheme(localStorage.getItem(THEME_STORAGE_KEY))) return;

    void (async () => {
      try {
        const data = await getPreferences();
        if (!data || !isTheme(data.theme)) return;
        if (isTheme(localStorage.getItem(THEME_STORAGE_KEY))) return;
        storeTheme(data.theme);
      } catch {
        // Keep the system default when preferences are unavailable.
      }
    })();
  }, [getPreferences]);

  return (
    <ThemeContext.Provider
      value={{ theme: resolvedTheme, preference: storedTheme, setTheme }}
    >
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const ctx = React.useContext(ThemeContext);
  if (!ctx) {
    throw new Error("useTheme must be used within a ThemeProvider");
  }
  return ctx;
}
