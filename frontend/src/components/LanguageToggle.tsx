"use client";

import { useState } from "react";
import { Button } from "@/components/Button";
import { useTranslation } from "@/lib/translations";
import { cn } from "@/lib/cn";

export type Language = "en" | "ar";

export function LanguageToggle({ className }: { className?: string }) {
  const { language, setLanguage, isRTL } = useTranslation();
  const [menuOpen, setMenuOpen] = useState(false);

  const languages: Array<{ value: Language; label: string; native: string }> = [
    { value: "en", label: "English", native: "English" },
    { value: "ar", label: "Arabic", native: "العربية" },
  ];

  return (
    <div className="relative inline-block">
      <Button
        variant="ghost"
        size="sm"
        onClick={() => setMenuOpen((open) => !open)}
        aria-label="Language settings"
        aria-expanded={menuOpen}
        className={cn("flex items-center gap-2", className)}
      >
        <span className="flex items-center gap-1">
          {isRTL ? "ع" : "EN"}
          <ChevronDownIcon size={14} />
        </span>
      </Button>

      {menuOpen && (
        <div
          className={cn(
            "absolute right-0 top-full z-40 mt-2 w-48 overflow-hidden rounded-lg border border-border bg-white shadow-lg dark:bg-surface dark:border-border",
            isRTL ? "left-0 right-auto text-right" : "",
          )}
          role="menu"
        >
          {languages.map((l) => {
            return (
              <button
                key={l.value}
                role="menuitem"
                type="button"
                onClick={() => {
                  setLanguage(l.value);
                  setMenuOpen(false);
                }}
                className={cn(
                  "flex w-full items-center gap-3 px-4 py-2.5 text-sm transition-colors",
                  l.value === language
                    ? "bg-blue-light text-blue-deep"
                    : "text-ink hover:bg-surface dark:text-ink dark:hover:bg-surface-secondary",
                )}
              >
                <span>{l.native}</span>
                {l.value === language && (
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
