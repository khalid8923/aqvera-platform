"use client";

import React, { useState } from "react";
import {
  PlayIcon,
  StopIcon,
  PaletteIcon,
  TerminalIcon,
} from "@/components/Icons";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

const SAMPLE_CODE = `function fibonacci(n: number): number {
  if (n <= 1) return n;
  return fibonacci(n - 1) + fibonacci(n - 2);
}

console.log(fibonacci(7)); // 13`;

interface CodeEditorProps {
  language?: string;
  value?: string;
  onRun?: () => void;
  className?: string;
}

export function CodeEditor({ language = "TypeScript", value = SAMPLE_CODE, onRun, className }: CodeEditorProps) {
  const [running, setRunning] = useState(false);

  const handleRun = () => {
    setRunning(true);
    setTimeout(() => setRunning(false), 1500);
    void onRun?.();
  };

  const lines = value.split("\n").length;

  return (
    <div className={cn("flex flex-col h-full rounded-xl border border-slate-border bg-slate-deep shadow-lg", className)}>
      {/* Editor toolbar */}
      <div className="flex items-center justify-between gap-3 border-b border-slate-border bg-slate-panel px-4 py-2.5">
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md border border-slate-border bg-slate-panel text-xs text-slate-text">
            <PaletteIcon size={12} />
          </div>
          <select
            defaultValue={language.toLowerCase()}
            className="block w-full min-w-0 bg-transparent border-none text-xs font-medium text-slate-text focus:outline-none cursor-pointer"
          >
            <option>TypeScript</option>
            <option>Python</option>
            <option>JavaScript</option>
            <option>Java</option>
            <option>C++</option>
            <option>Go</option>
            <option>Rust</option>
            <option>SQL</option>
          </select>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone="neutral">Read-only preview</Badge>
          <Button
            variant={running ? "danger" : "secondary"}
            size="sm"
            onClick={handleRun}
            disabled={running}
            className="h-8 px-3 gap-1.5 text-xs text-white hover:opacity-90 disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {running ? (
              <>
                <StopIcon size={12} className="animate-pulse" />
                <span>Running…</span>
              </>
            ) : (
              <>
                <PlayIcon size={12} />
                <span>Run</span>
              </>
            )}
          </Button>
        </div>
      </div>

      {/* Editor area */}
      <div className="flex-1 min-h-0 flex overflow-hidden">
        {/* Line numbers */}
        <div className="flex-none border-r border-slate-border bg-slate-panel/50 text-[11px] font-mono text-slate-muted select-none">
          <div className="flex flex-col px-2 py-4">
            {Array.from({ length: lines }).map((_, i) => (
              <div key={i} className="h-5 w-5 flex items-center justify-center">
                {i + 1}
              </div>
            ))}
          </div>
        </div>

        {/* Code */}
        <div className="flex-1 min-w-0 overflow-auto p-4 font-mono text-xs leading-6 text-slate-text">
          <pre className="whitespace-pre-wrap m-0">
            {value.split("\n").map((line, i) => (
              <React.Fragment key={i}>
                <span className="text-violet-deep/60">{line}</span>
                <br />
              </React.Fragment>
            ))}
          </pre>
        </div>
      </div>

      {/* Output panel */}
      <div className="border-t border-slate-border bg-slate-panel/50 p-3 text-[10px] font-mono text-slate-muted h-32 overflow-auto">
        <div className="flex items-center gap-1.5 mb-2">
          <TerminalIcon size={10} className="text-violet-deep" />
          <span>Terminal output</span>
        </div>
        <div className="space-y-1">
          <div className="flex items-start gap-1.5">
            <span className="text-violet-deep">&gt;</span>
            <span>fibonacci(7) → 13</span>
          </div>
          <div className="flex items-start gap-1.5 opacity-70">
            <span className="text-violet-deep">&gt;</span>
            <span>Execution time: 4ms</span>
          </div>
        </div>
        <p className="mt-2 text-[9px] text-slate-muted/70 italic">
          Read-only preview · code execution not connected
        </p>
      </div>
    </div>
  );
}
