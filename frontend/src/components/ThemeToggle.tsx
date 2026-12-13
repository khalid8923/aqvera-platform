"use client";

import { useState } from "react";
import { Button } from "@/components/Button";
import { useTheme } from "@/components/ThemeProvider";
import { cn } from "@/lib/cn";

export type Theme = "light" | "dark" | "system";

export function ThemeToggle({ className }: { className?: string }) {
  const { theme, setTheme } = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);

  const themes: Array<{ value: Theme; label: string; icon: React.ReactNode }> = [
    { value: "light", label: "Light", icon: <SunIcon size={16} /> },
    { value: "dark", label: "Dark", icon: <MoonIcon size={16} /> },
    { value: "system", label: "System", icon: <MonitorIcon size={16} /> },
  ];

  const active = themes.find((t) => t.value === theme);

  return (
    <div className="relative inline-block">
      <Button
        variant="ghost"
        size="sm"
        onClick={() => setMenuOpen((open) => !open)}
        aria-label="Theme settings"
        aria-expanded={menuOpen}
        className={cn("flex items-center gap-2", className)}
      >
        {active?.icon}
        <span className="hidden sm:block">
          {active ? active.label.charAt(0).toUpperCase() + active.label.slice(1) : ""}
        </span>
        <span className="shrink-0 transition-transform duration-200">
          <ChevronDownIcon size={14} />
        </span>
      </Button>

      {menuOpen && (
        <div
          className="absolute right-0 top-full z-40 mt-2 w-48 overflow-hidden rounded-lg border border-border bg-white shadow-lg dark:bg-surface dark:border-border"
          role="menu"
        >
          {themes.map((t) => {
            const active = t.value === theme;
            return (
              <button
                key={t.value}
                role="menuitem"
                type="button"
                onClick={() => {
                  setTheme(t.value);
                  setMenuOpen(false);
                }}
                className={cn(
                  "flex w-full items-center gap-3 px-4 py-2.5 text-sm transition-colors",
                  active
                    ? "bg-blue-light text-blue-deep"
                    : "text-ink hover:bg-surface dark:text-ink dark:hover:bg-surface-secondary",
                )}
              >
                {t.icon}
                <span>{t.label}</span>
                {active && (
                  <span className="ml-auto shrink-0">
                    <CheckIcon size={14} />
                  </span>
                )}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

function SunIcon({ size = 16 }: { size?: number }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <circle cx="12" cy="12" r="5" />
      <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
    </svg>
  );
}

function MoonIcon({ size = 16 }: { size?: number }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79" />
    </svg>
  );
}

function MonitorIcon({ size = 16 }: { size?: number }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect width="20" height="14" x="2" y="3" rx="2" />
      <line x1="12" y1="17" x2="12.01" y2="17" />
    </svg>
  );
}

function ChevronDownIcon({ size = 16 }: { size?: number }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M6 9l6 6 6-6" />
    </svg>
  );
}

function CheckIcon({ size = 16 }: { size?: number }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}
