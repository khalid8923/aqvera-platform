"use client";

import { useState } from "react";
import { CopyIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { cn } from "@/lib/cn";

interface CodeBlockProps {
  language: string;
  code: string;
}

function CodeBlock({ language, code }: CodeBlockProps) {
  const [copied, setCopied] = useState(false);

  return (
    <div className="relative my-4 rounded-xl border border-border bg-surface overflow-hidden">
      <div className="flex items-center justify-between border-b border-border bg-surface-secondary px-3 py-2 text-xs">
        <span className="text-muted">{language || "text"}</span>
        <Button
          variant="ghost"
          size="icon"
          onClick={() => {
            navigator.clipboard.writeText(code);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
          }}
          aria-label={copied ? "Copied" : "Copy code"}
        >
          {copied ? <CheckIcon size={14} /> : <CopyIcon size={14} />}
        </Button>
      </div>
      <pre className="p-4 overflow-x-auto text-sm font-mono text-ink">
        <code className="block">{escapeHtml(code)}</code>
      </pre>
    </div>
  );
}

function CheckIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}

function escapeHtml(text: string): string {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function parseInline(text: string): React.ReactNode {
  let result = text;
  // Bold **text**
  result = result.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  // Italic *text* (but not **)
  result = result.replace(/(?<!\*)\*([^*]+)\*(?!\*)/g, "<em>$1</em>");
  // Inline code `code`
  result = result.replace(/`([^`]+)`/g, "<code>$1</code>");
  // Links [text](url)
  result = result.replace(
    /\[([^\]]+)\]\(([^)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer" class="text-blue underline underline-offset-2 hover:text-blue-deep">$1</a>'
  );
  return result;
}

interface Block {
  type: "paragraph" | "heading" | "list" | "blockquote" | "table" | "code" | "math" | "hr" | "blank";
  level?: number;
  content?: string;
  items?: string[];
  language?: string;
  align?: string[];
  rows?: string[][];
}

function tokenizeMarkdown(markdown: string): Block[] {
  const blocks: Block[] = [];
  const lines = markdown.split("\n");
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    if (/^[-*_]{3,}\s*$/.test(line)) {
      blocks.push({ type: "hr", content: "" });
      i++;
      continue;
    }

    const headingMatch = line.match(/^(#{1,6})\s+(.+)/);
    if (headingMatch) {
      blocks.push({
        type: "heading",
        level: headingMatch[1].length,
        content: headingMatch[2],
      });
      i++;
      continue;
    }

    const codeFenceMatch = line.match(/^```(\w*)/);
    if (codeFenceMatch) {
      const language = codeFenceMatch[1];
      const codeLines: string[] = [];
      i++;
      while (i < lines.length && !lines[i].startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      i++;
      blocks.push({
        type: "code",
        language,
        content: codeLines.join("\n"),
      });
      continue;
    }

    if (line.trim() === "$$") {
      const mathLines: string[] = [];
      i++;
      while (i < lines.length && lines[i].trim() !== "$$") {
        mathLines.push(lines[i]);
        i++;
      }
      i++;
      blocks.push({
        type: "math",
        content: mathLines.join("\n"),
      });
      continue;
    }

    if (line.startsWith(">")) {
      const quoteLines: string[] = [];
      while (i < lines.length && lines[i].startsWith(">")) {
        quoteLines.push(lines[i].replace(/^>\s?/, ""));
        i++;
      }
      blocks.push({ type: "blockquote", content: quoteLines.join(" ") });
      continue;
    }

    if (/^\s*\|/.test(line)) {
      const tableRows: string[][] = [];
      let align: string[] = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) {
        const parts = lines[i].split("|");
        const cells = parts.map((c) => c.trim()).filter((_, idx) => idx > 0 && idx < parts.length - 1);
        if (cells.every((c) => /^:?-+:?$/.test(c))) {
          align = cells.map((c) =>
            c.startsWith(":") && c.endsWith(":") ? "center" : c.startsWith(":") ? "left" : "right"
          );
        } else {
          tableRows.push(cells);
        }
        i++;
      }
      blocks.push({ type: "table", rows: tableRows, align });
      continue;
    }

    if (/^\s*([-*+]|\d+\.)\s+/.test(line)) {
      const listItems: string[] = [];
      while (i < lines.length && /^\s*([-*+]|\d+\.)\s+/.test(lines[i])) {
        listItems.push(lines[i].replace(/^\s*([-*+]|\d+\.)\s+/, ""));
        i++;
      }
      blocks.push({ type: "list", items: listItems });
      continue;
    }

    if (line.trim() === "") {
      blocks.push({ type: "blank", content: "" });
      i++;
      continue;
    }

    const paraLines: string[] = [];
    while (i < lines.length) {
      const cur = lines[i];
      if (cur.trim() === "") break;
      if (/^(#{1,6})\s+/.test(cur)) break;
      if (/^```/.test(cur)) break;
      if (cur.startsWith(">")) break;
      if (/^\s*\|/.test(cur)) break;
      if (/^\s*([-*+]|\d+\.)\s+/.test(cur)) break;
      if (cur.trim() === "$$") break;
      paraLines.push(cur);
      i++;
    }
    if (paraLines.length > 0) {
      blocks.push({ type: "paragraph", content: paraLines.join(" ") });
    }
  }

  return blocks;
}

interface RichMessageProps {
  content: string;
  className?: string;
}

export function RichMessage({ content, className }: RichMessageProps) {
  const blocks = tokenizeMarkdown(content);

  return (
    <div className={cn("prose-sm text-ink leading-relaxed", className)}>
      {blocks.map((block, index) => {
        switch (block.type) {
          case "heading": {
            const Tag =
              block.level === 1 ? "h2" : block.level === 2 ? "h3" : block.level === 3 ? "h4" : "h5";
            const levelClass =
              block.level === 1 ? "text-xl" : block.level === 2 ? "text-lg" : "text-base";
            return (
              <Tag
                key={index}
                className={cn("font-editorial font-semibold text-ink mt-4 mb-2", levelClass)}
              >
                {parseInline(block.content ?? "")}
              </Tag>
            );
          }
          case "paragraph":
            return (
              <p key={index} className="my-3">
                {parseInline(block.content ?? "")}
              </p>
            );
          case "list":
            return (
              <ul key={index} className="my-3 pl-6 list-disc space-y-1">
                {block.items!.map((item, j) => (
                  <li key={j} className="break-words">
                    {parseInline(item)}
                  </li>
                ))}
              </ul>
            );
          case "blockquote":
            return (
              <blockquote key={index} className="my-3 border-l-2 border-blue bg-blue/10 pl-4 py-2 text-sm text-muted italic">
                {parseInline(block.content ?? "")}
              </blockquote>
            );
          case "table":
            return (
              <div key={index} className="my-4 overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse border border-border">
                  <thead>
                    <tr>
                      {block.rows?.[0]?.map((cell, j) => (
                        <th
                          key={j}
                          className={cn(
                            "border border-border px-3 py-2 text-xs font-semibold text-muted uppercase",
                            block.align?.[j] === "center" ? "text-center" : block.align?.[j] === "right" ? "text-right" : "text-left"
                          )}
                        >
                          {parseInline(cell)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {block.rows!.slice(1).map((row, rIdx) => (
                      <tr key={rIdx} className="border-b border-border/40">
                        {row.map((cell, cIdx) => (
                          <td
                            key={cIdx}
                            className={cn(
                              "border border-border/40 px-3 py-2 text-sm",
                              block.align?.[cIdx] === "center" ? "text-center" : block.align?.[cIdx] === "right" ? "text-right" : "text-left"
                            )}
                          >
                            {parseInline(cell)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          case "code":
            return <CodeBlock key={index} language={block.language ?? "text"} code={block.content ?? ""} />;
          case "math":
            return (
              <div key={index} className="my-4 rounded-xl border border-border bg-surface p-4">
                <div className="flex items-center justify-between border-b border-border bg-surface-secondary px-3 py-1.5 text-xs">
                  <span className="text-muted">Mathematical expression</span>
                </div>
                <pre className="p-4 overflow-x-auto text-sm font-mono text-ink whitespace-pre-wrap">
                  {block.content ?? ""}
                </pre>
              </div>
            );
          case "hr":
            return <hr key={index} className="my-4 border border-border/40" />;
          case "blank":
            return null;
          default:
            return null;
        }
      })}
    </div>
  );
}
