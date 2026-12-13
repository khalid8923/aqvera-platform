"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "@/components/AuthContext";

export type Theme = "light" | "dark" | "system";

const THEME_STORAGE_KEY = "aqvera_ui_theme";

function getStoredTheme(): Theme {
  if (typeof window === "undefined") return "system";
  const stored = localStorage.getItem(THEME_STORAGE_KEY);
  if (stored === "light" || stored === "dark" || stored === "system") {
    return stored;
  }
  return "system";
}

function setStoredTheme(theme: Theme): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(THEME_STORAGE_KEY, theme);
}

function resolveTheme(theme: Theme): "light" | "dark" {
  if (theme === "system") {
    if (typeof window === "undefined") return "light";
    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }
  return theme;
}

function applyTheme(resolved: "light" | "dark"): void {
  if (typeof document === "undefined") return;
  if (resolved === "dark") {
    document.documentElement.classList.add("dark");
  } else {
    document.documentElement.classList.remove("dark");
  }
}

interface ThemeContextValue {
  theme: "light" | "dark";
  setTheme: (theme: Theme) => void;
}

const ThemeContext = React.createContext<ThemeContextValue | null>(null);

interface ThemeProviderProps {
  children: React.ReactNode;
}

export function ThemeProvider({ children }: ThemeProviderProps) {
  const { getPreferences, updatePreferences } = useAuth();
  const [storedTheme, setStoredThemeState] = useState<Theme>(() =>
    getStoredTheme(),
  );
  const [resolvedTheme, setResolvedTheme] = useState<"light" | "dark">(
    () => resolveTheme(getStoredTheme()),
  );
  const mountedRef = useRef(false);
  const [prefsLoaded, setPrefsLoaded] = useState(false);

  const updateTheme = useCallback(
    (next: Theme) => {
      setStoredThemeState(next);
      setStoredTheme(next);
      const resolved = resolveTheme(next);
      setResolvedTheme(resolved);
      applyTheme(resolved);
      void updatePreferences({ theme: next });
    },
    [updatePreferences],
  );

  // Apply theme on mount and when stored theme changes
  useEffect(() => {
    if (mountedRef.current) {
      const resolved = resolveTheme(storedTheme);
      setResolvedTheme(resolved);
      applyTheme(resolved);
    }
    mountedRef.current = true;

    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const handler = (event: MediaQueryListEvent) => {
      if (storedTheme === "system") {
        const resolved = event.matches ? "dark" : "light";
        setResolvedTheme(resolved);
        applyTheme(resolved);
      }
    };
    media.addEventListener("change", handler);
    return () => media.removeEventListener("change", handler);
  }, [storedTheme]);

  // Sync with backend preference when it loads
  useEffect(() => {
    if (!mountedRef.current || prefsLoaded) return;
    void (async () => {
      try {
        const data = await getPreferences();
        if (data && data.theme) {
          const backendTheme = data.theme as Theme;
          if (backendTheme !== storedTheme) {
            setStoredThemeState(backendTheme);
            const resolved = resolveTheme(backendTheme);
            setResolvedTheme(resolved);
            applyTheme(resolved);
          }
        }
      } catch {
        // Ignore errors loading preferences
      } finally {
        setPrefsLoaded(true);
      }
    })();
  }, [prefsLoaded, getPreferences, storedTheme]);

  return (
    <ThemeContext.Provider value={{ theme: resolvedTheme, setTheme: updateTheme }}>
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
