"use client";

import { useCallback } from "react";
import { cn } from "@/lib/cn";
import { FileTextIcon, CloseIcon } from "@/components/Icons";
import type { IDEFile } from "@/lib/ide";

interface EditorTabProps {
  file: IDEFile;
  active: boolean;
  onSelect: (path: string) => void;
  onClose: (path: string) => void;
  className?: string;
}

export function EditorTab({
  file,
  active,
  onSelect,
  onClose,
  className,
}: EditorTabProps) {
  return (
    <button
      onClick={() => onSelect(file.path)}
      onMouseDown={(e) => e.preventDefault()}
      className={cn(
        "flex items-center gap-2 rounded-md border px-3 py-2 text-sm transition-colors min-w-[120px]",
        active
          ? "bg-baby-blue/20 border-baby-blue text-baby-blue-deef shadow-sm"
          : "border-transparent bg-surface text-ink hover:bg-surface-secondary",
        className,
      )}
    >
      <div className="flex items-center gap-2 min-w-0">
        <FileTextIcon size={13} className="shrink-0" />
        <span className="truncate min-w-0">{file.name}</span>
        {file.dirty && <span className="ml-1 inline-block h-1.5 w-1.5 rounded-full bg-orange-deef" aria-label="unsaved changes" />}
      </div>
      <button
        onClick={(e) => {
          e.stopPropagation();
          onClose(file.path);
        }}
        className="flex-shrink-0 p-1 text-muted hover:text-orange-deef hover:bg-orange-light/40 rounded-md"
        aria-label={cn(`Close ${file.name}`)}
      >
        <CloseIcon size={12} />
      </button>
    </button>
  );
}

interface EditorTabsProps {
  files: IDEFile[];
  activePath: string | null;
  onSelect: (path: string) => void;
  onClose: (path: string) => void;
  className?: string;
}

export function EditorTabs({
  files,
  activePath,
  onSelect,
  onClose,
  className,
}: EditorTabsProps) {
  const handleSelect = useCallback(
    (path: string) => {
      onSelect(path);
    },
    [onSelect],
  );

  return (
    <div className={cn("border-b border-border bg-surface-secondary/40 flex flex-col", className)}>
      <div className="flex-1 overflow-x-auto overflow-y-hidden px-2 py-2 scrollbar-hide sm:px-4">
        <div className="flex items-center gap-1 min-w-max">
          {files.map((file) => (
            <EditorTab
              key={file.path}
              file={file}
              active={file.path === activePath}
              onSelect={handleSelect}
              onClose={onClose}
            />
          ))}
        </div>
      </div>
      {files.length === 0 && (
        <div className="px-4 py-3 text-xs text-muted">
          No files open. Create or open a file to begin editing.
        </div>
      )}
    </div>
  );
}
