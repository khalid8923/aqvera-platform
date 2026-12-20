"use client";

import { useCallback, useRef, useState } from "react";
import { cn } from "@/lib/cn";
import { type LanguageId, highlightLine, DEFAULT_SETTINGS } from "@/lib/ide";

type TokenKind =
  | "keyword"
  | "string"
  | "comment"
  | "number"
  | "function"
  | "type"
  | "operator"
  | "tag"
  | "attr"
  | "builtin"
  | "plain";

const TOKEN_CLASSES: Record<TokenKind, string> = {
  keyword: "text-violet-deef",
  string: "text-green-deef",
  comment: "text-slate-muted italic",
  number: "text-orange-deef",
  function: "text-blue-deef",
  type: "text-cyan-deef",
  operator: "text-ink",
  tag: "text-red-deef",
  attr: "text-yellow-deef",
  builtin: "text-pink-deef",
  plain: "text-ink",
};

interface CodeEditorProps {
  value: string;
  language: LanguageId;
  readOnly?: boolean;
  onChange?: (value: string) => void;
  onCursorChange?: (cursor: { line: number; column: number }) => void;
  onSelectionChange?: (selection: { start: { line: number; column: number }; end: { line: number; column: number } } | null) => void;
  diagnostics?: Array<{ line: number; column: number; message: string; severity: "error" | "warning" | "info" }>;
  theme?: "aquvera-dark" | "aquvera-light";
  fontSize?: number;
  tabSize?: number;
  lineNumbers?: boolean;
  className?: string;
  "data-testid"?: string;
}

const THEME_CLASSES: Record<string, { surface: string; text: string; cursor: string }> = {
  "aquvera-dark": {
    surface: "bg-slate-deep",
    text: "text-slate-text",
    cursor: "caret-slate-text",
  },
  "aquvera-light": {
    surface: "bg-surface",
    text: "text-ink",
    cursor: "caret-ink",
  },
};

function getCursorPos(value: string, index: number): { line: number; column: number } {
  const valueLines = value.split("\n");
  let line = 1;
  let column = 1;
  let offset = 0;
  for (let i = 0; i < index; i += 1) {
    if (valueLines[i] === undefined) break;
    offset += valueLines[i].length + 1;
    line += 1;
    column = 1;
  }
  column = index - (offset - valueLines[line - 1]?.length ?? 0) - 1 + 1;
  return { line, column: Math.max(1, column) };
}

export function CodeEditor({
  value,
  language,
  readOnly = false,
  onChange,
  onCursorChange,
  onSelectionChange,
  diagnostics = [],
  theme = "aquvera-dark",
  fontSize = DEFAULT_SETTINGS.fontSize,
  tabSize = DEFAULT_SETTINGS.tabSize,
  lineNumbers = true,
  className,
  "data-testid": dataTestId,
}: CodeEditorProps) {
  const themeConfig = THEME_CLASSES[theme] ?? THEME_CLASSES["aquvera-dark"];
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const highlightRef = useRef<HTMLPreElement>(null);
  const [cursor, setCursor] = useState({ line: 1, column: 1 });
  const [scrollTop, setScrollTop] = useState(0);
  const lines = value.split("\n");

  const handleScroll = useCallback((event: React.UIEvent<HTMLTextAreaElement>) => {
    const target = event.currentTarget;
    setScrollTop(target.scrollTop);
    if (highlightRef.current) highlightRef.current.scrollTop = target.scrollTop;
  }, []);

  const handleChange = useCallback(
    (event: React.ChangeEvent<HTMLTextAreaElement>) => {
      void onChange?.(event.target.value);
    },
    [onChange],
  );

  const handleSelect = useCallback(() => {
    const target = textareaRef.current;
    if (!target) return;
    const start = getCursorPos(value, target.selectionStart ?? 0);
    const end = getCursorPos(value, target.selectionEnd ?? 0);
    setCursor(end);
    void onCursorChange?.(end);
    void onSelectionChange?.({ start, end });
  }, [value, onCursorChange, onSelectionChange]);

  const handleKeyDown = useCallback(
    (event: React.KeyboardEvent<HTMLTextAreaElement>) => {
      if (event.key === "Tab") {
        event.preventDefault();
        const target = textareaRef.current;
        if (!target) return;
        const start = target.selectionStart ?? 0;
        const end = target.selectionEnd ?? 0;
        const insert = " ".repeat(tabSize);
        const newValue = value.slice(0, start) + insert + value.slice(end);
        void onChange?.(newValue);
        target.selectionStart = start + insert.length;
        target.selectionEnd = start + insert.length;
        void onSelectionChange?.({
          start: getCursorPos(value, start),
          end: getCursorPos(value, start + insert.length),
        });
        void onCursorChange?.(getCursorPos(value, start + insert.length));
      }
    },
    [value, tabSize, onChange, onSelectionChange, onCursorChange],
  );

  const highlightedLines = lines.map((line, index) => {
    const tokens = highlightLine(line, language);
    const diag = diagnostics.find((d) => d.line === index + 1);
    return (
      <div key={index} className="flex items-start gap-1 leading-[1.55]">
        <span
          className={cn(
            "shrink-0 w-4 flex-shrink-0",
            diag?.severity === "error" ? "text-orange-deef" : diag?.severity === "warning" ? "text-yellow-deef" : "text-transparent",
          )}
          aria-hidden="true"
        >
          •
        </span>
        {tokens.map((token, ti) => (
          <span
            key={ti}
            className={cn("inline-block px-0.5", TOKEN_CLASSES[token.kind], themeConfig.text)}
          >
            {escapeHtml(token.text)}
          </span>
        ))}
        <br />
      </div>
    );
  });

  const lineNumberNodes = lines.map((_, index) => (
    <div key={index} className="w-4 text-right px-2" style={{ minHeight: `${fontSize * 1.55}px` }}>
      {index + 1}
    </div>
  ));

  return (
    <div
      className={cn(
        "flex flex-col h-full w-full rounded-xl border border-border shadow-sm overflow-hidden",
        themeConfig.surface,
        className,
      )}
      data-testid={dataTestId}
    >
      <div className="flex items-center justify-between gap-2 border-b border-border bg-surface-secondary/40 px-3 py-1.5">
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <span className="text-[10px] font-medium text-muted uppercase tracking-wider">{language}</span>
          <span className="w-px h-3 bg-border mx-1.5" aria-hidden="true" />
          <span className="text-[10px] text-muted">{lines.length} lines · {value.length} chars</span>
        </div>
        <div className="flex items-center gap-1">
          <span className="text-[10px] text-muted">L{cursor.line} C{cursor.column}</span>
        </div>
      </div>

      <div className="flex-1 min-h-0 flex overflow-hidden">
        {lineNumbers && (
          <div className="flex-none border-r border-border bg-surface-secondary/30 text-[11px] font-mono text-slate-muted select-none user-select-none">
            <div className="flex flex-col px-1.5 py-2">{lineNumberNodes}</div>
          </div>
        )}
        <div className="flex-1 min-w-0 relative overflow-auto">
          <pre
            ref={highlightRef}
            className={cn("absolute inset-0 m-0 p-4 font-mono leading-[1.55] overflow-hidden pointer-events-none select-none", themeConfig.surface)}
            style={{ fontSize, lineHeight: `${fontSize * 1.55}px`, scrollTop }}
          >
            {highlightedLines}
          </pre>
          <textarea
            ref={textareaRef}
            value={value}
            onChange={handleChange}
            onSelect={handleSelect}
            onScroll={handleScroll}
            onKeyDown={handleKeyDown}
            onClick={handleSelect}
            onBlur={handleSelect}
            readOnly={readOnly}
            spellCheck={false}
            autoComplete="off"
            autoCorrect="off"
            autoCapitalize="off"
            wrap="off"
            className={cn(
              "absolute inset-0 m-0 p-4 w-full h-full font-mono leading-[1.55]",
              themeConfig.text,
              themeConfig.cursor,
              readOnly ? "pointer-events-none select-text" : "pointer-events-auto",
              fontSize ? `text-[${fontSize}px]` : "",
            )}
            aria-label="Code editor"
            data-testid={dataTestId ? `${dataTestId}-textarea` : undefined}
          />
        </div>
      </div>
    </div>
  );
}

function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[ch] ?? ch));
}
