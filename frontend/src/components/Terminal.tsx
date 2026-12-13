"use client";

import { useState, useRef, useEffect } from "react";
import { PlayIcon, StopIcon, PaletteIcon, CopyIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { cn } from "@/lib/cn";

const INITIAL_LINES = [
  "welcome to aqvera developer studio",
  "type 'help' for available commands",
  "",
];

interface TerminalProps {
  className?: string;
}

export function Terminal({ className }: TerminalProps) {
  const [lines, setLines] = useState<string[]>(INITIAL_LINES);
  const [input, setInput] = useState("");
  const [focused, setFocused] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [lines]);

  const handleInputChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setInput(event.target.value);
  };

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!input.trim()) return;
    const cmd = input.trim();
    setLines((prev) => [...prev, `> ${cmd}`]);

    const response = runCommand(cmd);
    setTimeout(() => {
      setLines((prev) => [...prev, response]);
    }, 300);
    setInput("");
  };

  const runCommand = (cmd: string): string => {
    const lower = cmd.toLowerCase();
    if (lower === "help") {
      return "Available: help, clear, run, new, status · read-only preview";
    }
    if (lower === "clear") {
      setLines(INITIAL_LINES);
      return "";
    }
    if (lower === "status") {
      return "Environment: ready · Language: TypeScript · Execution: simulated";
    }
    if (lower.startsWith("run")) {
      return "Executing script… (read-only preview · no real execution)";
    }
    if (lower.startsWith("new")) {
      return "New project scaffolded: my-app/ (preview only)";
    }
    return `command not found: ${cmd}`;
  };

  if (!focused) {
    return (
      <div className={cn("flex flex-col h-full rounded-xl border border-slate-border bg-slate-deep shadow-lg", className)}>
        <div className="flex items-center justify-between gap-3 border-b border-slate-border bg-slate-panel px-4 py-2.5">
          <div className="flex items-center gap-2 flex-1 min-w-0">
            <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md border border-slate-border bg-slate-panel text-xs text-slate-text">
              <PaletteIcon size={12} />
            </div>
            <span className="text-xs font-medium text-slate-text">Terminal</span>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={() => setFocused(true)} className="h-7 px-2 text-xs text-slate-text hover:bg-slate-border">
              <PlayIcon size={12} />
              <span className="hidden sm:inline">Open</span>
            </Button>
          </div>
        </div>
        <div className="flex-1 min-h-0 p-4 bg-slate-panel/20 flex items-center justify-center">
          <p className="text-[10px] text-slate-muted/60 italic text-center">
            Terminal panel · click to open interactive console
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className={cn("flex flex-col h-full rounded-xl border border-slate-border bg-slate-deep shadow-lg", className)}>
      <div className="flex items-center justify-between gap-3 border-b border-slate-border bg-slate-panel px-4 py-2.5">
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md border border-slate-border bg-slate-panel text-xs text-slate-text">
            <PaletteIcon size={12} />
          </div>
          <span className="text-xs font-medium text-slate-text">Terminal</span>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => setFocused(false)} className="h-7 px-2 text-xs text-slate-text hover:bg-slate-border">
            <StopIcon size={12} />
          </Button>
          <Button variant="ghost" size="sm" onClick={() => {}} className="h-7 px-2 text-xs text-slate-text hover:bg-slate-border">
            <CopyIcon size={12} />
          </Button>
        </div>
      </div>

      <div className="flex-1 min-h-0 overflow-y-auto p-4 font-mono text-xs text-slate-text space-y-1">
        {lines.map((line, i) => (
          <div key={i} className="whitespace-pre-wrap">
            {line}
          </div>
        ))}
        <div ref={endRef} />
      </div>

      <div className="border-t border-slate-border bg-slate-panel p-3 flex items-center gap-2">
        <span className="text-xs font-mono text-violet-deep flex-shrink-0">$</span>
        <form onSubmit={handleSubmit} className="flex-1 min-w-0">
          <input
            autoFocus
            value={input}
            onChange={handleInputChange}
            onSubmit={handleSubmit}
            placeholder="Enter command…"
            className="w-full bg-transparent border-none text-xs text-slate-text focus:outline-none placeholder:text-slate-muted/50"
          />
        </form>
      </div>
    </div>
  );
}
