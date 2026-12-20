"use client";

import { cn } from "@/lib/cn";
import { FileTextIcon, EyeIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Alert } from "@/components/Alert";
import type { IDEContextRedactionResult } from "@/lib/ide";

interface IDEContextPanelProps {
  context: IDEContextRedactionResult;
  onCopy: () => void;
  className?: string;
}

export function IDEContextPanel({
  context,
  onCopy,
  className,
}: IDEContextPanelProps) {
  const { context: ctx, redacted, secretsRedactedCount, sizeBytes, truncated } = context;

  const kb = (sizeBytes / 1024).toFixed(2);

  return (
    <div className={cn("border border-border rounded-xl bg-surface-secondary/40 p-4 text-sm", className)}>
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-semibold text-ink">IDE context to share with AI</h3>
        <Button variant="ghost" size="sm" onClick={onCopy} disabled={copied}>
          {copied ? <span>Copied</span> : <EyeIcon size={14} />} 
        </Button>
      </div>

      {redacted && (
        <Alert tone="info" title="Secrets redacted">
          {secretsRedactedCount} potential secret(s) were replaced with
          &quot;[REDACTED]&quot; before sharing. Credentials and keys are never sent to the AI.
        </Alert>
      )}

      <div className="mt-3 space-x-3 text-xs">
        <span className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full {truncated ? 'bg-orange-deef' : 'bg-green-deef'}" aria-hidden="true" />
          {truncated ? "Content truncated" : "Within size limits"}
        </span>
        <span className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-blue-deef" aria-hidden="true" />
          {kb} KiB payload
        </span>
        <span className="flex items-center gap-1">
          <FileTextIcon size={12} className="text-muted" />
          {ctx.openFiles.length} open file(s)
        </span>
        <span className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-baby-blue-deef" aria-hidden="true" />
          {ctx.diagnostics.length} diagnostic(s)
        </span>
      </div>

      <div className="mt-3 rounded-lg border border-border bg-surface p-3 overflow-auto max-h-64 text-[11px] font-mono text-ink leading-relaxed">
        <pre className="whitespace-pre-wrap m-0">{serializeForDisplay(ctx)}</pre>
      </div>
    </div>
  );
}

function serializeForDisplay(ctx: { [key: string]: unknown }): string {
  const lines: string[] = [];
  const walk = (value: unknown, indent: number) => {
    const pad = "  ".repeat(indent);
    if (value === null) { lines.push(`${pad}null`); return; }
    if (Array.isArray(value)) {
      lines.push(`${pad}[`);
      for (const item of value) walk(item, indent + 1);
      lines.push(`${pad}]`);
      return;
    }
    if (value && typeof value === "object") {
      lines.push(`${pad}{`);
      for (const [k, v] of Object.entries(value as Record<string, unknown>)) {
        lines.push(`${pad}  ${k}:`);
        walk(v, indent + 2);
      }
      lines.push(`${pad}}`);
      return;
    }
    lines.push(`${pad}${String(value)}`);
  };
  walk(ctx, 0);
  return lines.join("\n");
}
