"use client";

import { cn } from "@/lib/cn";
import { type LanguageId } from "@/lib/ide";
import { LockIcon } from "@/components/Icons";

interface IDEStatusBarProps {
  language: LanguageId;
  cursor: { line: number; column: number } | null;
  readOnly: boolean;
  dirty: boolean;
  className?: string;
}

export function IDEStatusBar({
  language,
  cursor,
  readOnly,
  dirty,
  className,
}: IDEStatusBarProps) {
  return (
    <div
      className={cn(
        "flex items-center justify-between border-t border-border bg-surface-secondary px-3 py-1.5 text-[10px] text-muted select-none",
        className,
      )}
    >
      <div className="flex items-center gap-4">
        <span>
          {cursor ? `L{cursor.line} C{cursor.column}` : "L1 C1"}
        </span>
        <span className="w-px h-3 bg-border mx-2" aria-hidden="true" />
        <span>{language}</span>
      </div>
      <div className="flex items-center gap-3">
        {dirty && (
          <span className="flex items-center gap-1 text-orange-deef font-medium">
            <span className="h-2 w-2 rounded-full bg-orange-deef" aria-hidden="true" />
            Unsaved changes
          </span>
        )}
        {readOnly && (
          <span className="flex items-center gap-1">
            <LockIcon size={12} />
            Read-only
          </span>
        )}
      </div>
    </div>
  );
}
