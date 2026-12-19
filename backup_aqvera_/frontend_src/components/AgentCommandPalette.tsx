// AI Agent Command Palette
// Quick actions the user can invoke via the AI companion

import * as React from "react";
import { useEffect, useRef, useState } from "react";
import { cn } from "@/lib/cn";
import {
  SearchIcon,
  BookIcon,
  DashboardIcon,
  ChartIcon,
  ClipboardIcon,
  SettingsIcon,
  NotebookIcon,
  SparkIcon,
  ArrowRightIcon,
} from "@/components/Icons";
import { Button } from "@/components/Button";

export interface QuickAction {
  id: string;
  label: string;
  description: string;
  icon: React.ComponentType<{ size?: number }>;
  action: () => void;
  shortcut?: string;
}

const QUICK_ACTIONS: QuickAction[] = [
  {
    id: "search_courses",
    label: "Search courses",
    description: "Find courses by topic, domain, or keyword",
    icon: SearchIcon,
    action: () => {},
  },
  {
    id: "open_course_library",
    label: "Browse course library",
    description: "View all your courses and create new ones",
    icon: BookIcon,
    action: () => {},
  },
  {
    id: "open_dashboard",
    label: "Go to dashboard",
    description: "Return to your learning dashboard",
    icon: DashboardIcon,
    action: () => {},
  },
  {
    id: "open_progress",
    label: "View learning progress",
    description: "See mastery estimates and evidence",
    icon: ChartIcon,
    action: () => {},
  },
  {
    id: "open_assessments",
    label: "Open assessments",
    description: "Practice quizzes and mock exams",
    icon: ClipboardIcon,
    action: () => {},
  },
  {
    id: "open_notes",
    label: "Open my notes",
    description: "Review and edit study notes",
    icon: NotebookIcon,
    action: () => {},
  },
  {
    id: "open_settings",
    label: "Open settings",
    description: "Manage account and study preferences",
    icon: SettingsIcon,
    action: () => {},
  },
];

export function AgentCommandPalette({
  isOpen,
  onClose,
  onAction,
}: {
  isOpen: boolean;
  onClose: () => void;
  onAction: (action: QuickAction) => void;
}) {
  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);

  const filteredActions = QUICK_ACTIONS.filter(
    (action) =>
      action.label.toLowerCase().includes(query.toLowerCase()) ||
      action.description.toLowerCase().includes(query.toLowerCase())
  );

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (!isOpen) return;
      if (event.key === "Escape") {
        onClose();
        return;
      }
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setSelectedIndex((i) => Math.min(i + 1, filteredActions.length - 1));
      }
      if (event.key === "ArrowUp") {
        event.preventDefault();
        setSelectedIndex((i) => Math.max(i - 1, 0));
      }
      if (event.key === "Enter" && filteredActions[selectedIndex]) {
        event.preventDefault();
        onAction(filteredActions[selectedIndex]);
        onClose();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, filteredActions, selectedIndex, onAction, onClose]);

  // Reset state when opening - using a ref to avoid cascade
  const initializedRef = useRef(false);
  useEffect(() => {
    if (isOpen && !initializedRef.current) {
      initializedRef.current = true;
      setSelectedIndex(0);
      setQuery("");
    } else if (!isOpen) {
      initializedRef.current = false;
    }
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-[300] flex items-start justify-center pt-16">
      <div className="absolute inset-0 bg-overlay backdrop-blur-sm" onClick={onClose} />
      <div className="relative z-10 w-full max-w-md rounded-xl border border-border bg-surface shadow-2xl overflow-hidden">
        <div className="border-b border-border px-4 py-3">
          <div className="relative">
            <SearchIcon size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Type a command…"
              className="w-full pl-10 pr-4 py-2 rounded-md border border-border bg-surface text-sm text-ink placeholder:text-muted focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/40"
              autoFocus
            />
            <kbd className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-muted px-1.5 py-0.5 rounded bg-surface-secondary">
              ⌘K
            </kbd>
          </div>
        </div>
        <div className="max-h-96 overflow-y-auto">
          {filteredActions.length === 0 ? (
            <div className="p-6 text-center text-sm text-muted">No matching commands</div>
          ) : (
            <ul role="listbox" aria-label="Available commands">
              {filteredActions.map((action, index) => (
                <li
                  key={action.id}
                  role="option"
                  aria-selected={index === selectedIndex}
                  onClick={() => {
                    onAction(action);
                    onClose();
                  }}
                  className={cn(
                    "flex items-center gap-3 px-4 py-3 text-sm transition-colors",
                    index === selectedIndex
                      ? "bg-baby-blue/50 text-ink"
                      : "hover:bg-surface-secondary text-ink"
                  )}
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-baby-blue/30 text-baby-blue-text">
                    <action.icon size={16} />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="font-medium truncate">{action.label}</p>
                    <p className="text-xs text-muted truncate">{action.description}</p>
                  </div>
                  <ArrowRightIcon size={16} className="text-muted" />
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="border-t border-border px-4 py-3 text-xs text-muted text-center">
          Use ↑↓ to navigate, Enter to select, Esc to close
        </div>
      </div>
    </div>
  );
}

export function AgentCommandPaletteTrigger({
  onOpen,
}: {
  onOpen: () => void;
}) {
  return (
    <Button
      variant="ghost"
      size="sm"
      onClick={onOpen}
      className="gap-1.5"
    >
      <SparkIcon size={14} />
      <span className="hidden sm:inline">Commands</span>
      <kbd className="hidden md:inline-flex items-center gap-1 px-1.5 py-0.5 text-[10px] font-mono text-muted bg-surface-secondary rounded">
        <span>⌘</span>K
      </kbd>
    </Button>
  );
}