"use client";

import { useEffect, useState } from "react";
import { SectionIcon, ChevronRightIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";
import { cn } from "@/lib/cn";

type ToolLevel = "core" | "advanced" | "expert";

interface DevTool {
  id: string;
  name: string;
  category: string;
  difficulty: ToolLevel;
  available: boolean;
  unavailable_reason: string | null;
  description: string;
}

interface FormulaCategory {
  id: string;
  label: string;
  description: string;
  iconId: string;
}

const FORMULA_CATEGORIES: FormulaCategory[] = [
  {
    id: "problem-framing",
    label: "Problem Framing & Architecture",
    description: "AI problem framing, system architecture design, model provider exploration.",
    iconId: "ChipIcon",
  },
  {
    id: "llm-playground",
    label: "LLM Playground & Prompting",
    description: "Token analysis, prompt engineering, prompt comparison, LLM experimentation.",
    iconId: "BrainCircuitIcon",
  },
  {
    id: "structured-output",
    label: "Structured Outputs & Tool Calling",
    description: "JSON Schema builder, function calling simulator, API integration design.",
    iconId: "ConnectionIcon",
  },
  {
    id: "document-ingestion",
    label: "Document Ingestion & Chunking",
    description: "Document parsing, chunking strategy exploration, ingestion pipeline design.",
    iconId: "ChipIcon",
  },
  {
    id: "embeddings",
    label: "Embeddings & Vector Search",
    description: "Embeddings explorer, vector search playground, similarity analysis.",
    iconId: "NeuralNodeIcon",
  },
  {
    id: "rag-pipeline",
    label: "RAG Pipeline & Retrieval",
    description: "RAG pipeline builder, retrieval evaluation, grounded response analysis.",
    iconId: "NeuralNodeIcon",
  },
  {
    id: "response-testing",
    label: "Response Testing & Model Comparison",
    description: "Response testing, model comparison, architecture visualization.",
    iconId: "BrainCircuitIcon",
  },
  {
    id: "agent-builder",
    label: "AI Agents & Orchestration",
    description: "Agent builder, planning visualizer, memory explorer, multi-agent orchestration.",
    iconId: "RobotIcon",
  },
  {
    id: "human-in-loop",
    label: "Human-in-the-Loop & Permissions",
    description: "Human approval workflows, tool permission simulator, prompt injection testing.",
    iconId: "ChipIcon",
  },
  {
    id: "evaluation",
    label: "Evaluation & Reliability",
    description: "Hallucination analysis, evaluation dataset builder, regression testing workspace.",
    iconId: "BrainCircuitIcon",
  },
  {
    id: "multimodal",
    label: "Multimodal AI",
    description: "Multimodal playground, vision & document lab, speech & audio workspace.",
    iconId: "ChipIcon",
  },
  {
    id: "workflow-automation",
    label: "Workflow Automation",
    description: "Workflow automation designer, observability dashboard, cost optimization lab.",
    iconId: "RobotIcon",
  },
  {
    id: "inference-performance",
    label: "Inference & Performance",
    description: "Inference performance analyzer, token usage & cost optimization lab.",
    iconId: "NeuralNodeIcon",
  },
  {
    id: "security",
    label: "AI Security & Deployment",
    description: "Security testing workspace, deployment preparation, production monitoring simulator.",
    iconId: "ChipIcon",
  },
];

interface AISystemsFormulaLibraryProps {
  className?: string;
}

export function AISystemsFormulaLibrary({ className }: AISystemsFormulaLibraryProps) {
  const [tools, setTools] = useState<DevTool[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        setLoading(true);
        const res = await fetch(
          `/api/tools/catalog?domain=${encodeURIComponent("ai_systems")}`,
        );
        if (!res.ok) {
          if (!cancelled) {
            setTools([]);
            setLoading(false);
          }
          return;
        }
        const data = await res.json();
        const list = Array.isArray(data?.tools) ? data.tools : [];
        if (!cancelled) {
          setTools(
            list.map((t: Record<string, unknown>) => ({
              id: String(t.id ?? ""),
              name: String(t.name ?? ""),
              category: String(t.category ?? "general"),
              difficulty: (String(t.difficulty ?? "core") as ToolLevel) ?? "core",
              available: Boolean(t.available ?? true),
              unavailable_reason: t.unavailable_reason ?? null,
              description: String(t.description ?? ""),
            })),
          );
          setLoading(false);
        }
      } catch {
        if (!cancelled) {
          setTools([]);
          setLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const filteredTools = tools.filter(
    (t) =>
      t.name.toLowerCase().includes("") ||
      t.category.toLowerCase().includes(""),
  );

  if (loading) {
    return (
      <section
        className={cn(
          "rounded-xl border border-border bg-surface p-5",
          className,
        )}
      >
        <h3 className="font-editorial text-md font-semibold text-ink mb-4">
          AI Systems tool library
        </h3>
        <div className="h-8 w-full animate-pulse rounded-md bg-surface-secondary" />
      </section>
    );
  }

  return (
    <section className={cn("space-y-5", className)}>
      <h3 className="font-editorial text-md font-semibold text-ink">
        AI Systems tool library
      </h3>

      <p className="text-sm text-muted">
        Browse AI engineering tools organized by category, from prompt
        engineering to agent orchestration and production monitoring.
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {FORMULA_CATEGORIES.map((category) => {
          const categoryTools = filteredTools.filter(
            (t) => t.category.toLowerCase() === category.id,
          );
          return (
            <article
              key={category.id}
              className="group rounded-xl border p-4 transition-colors hover:border-ai/60 hover:shadow-sm"
            >
              <div className="flex items-start justify-between gap-2 mb-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-ai-light text-ai-deep">
                  <SectionIcon id={category.id} size={16} className="text-muted" />
                </div>
                <Badge tone="neutral">{categoryTools.length}</Badge>
              </div>
              <h4 className="font-medium text-ink leading-snug">
                {category.label}
              </h4>
              <p className="mt-1 text-[11px] leading-relaxed text-muted line-clamp-2">
                {category.description}
              </p>

              <div className="mt-4 border-t border-ai-grid/40 pt-3 space-y-2">
                {categoryTools.length === 0 ? (
                  <p className="text-[11px] text-muted/70 italic">
                    No tools in this category yet.
                  </p>
                ) : (
                  categoryTools.map((tool) => (
                    <div key={tool.id} className="space-y-1">
                      <div
                        className="flex items-center justify-between gap-2 px-2 py-1.5 rounded-lg border border-surface-secondary text-sm"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <SectionIcon id={tool.category} size={14} className="text-muted shrink-0" />
                          <span className="font-medium text-ink truncate">{tool.name}</span>
                        </div>
                        <span
                          className={`flex h-2 w-2 items-center justify-center rounded-full border border-current text-[7px] ${
                            tool.available ? "border-success text-success" : "border-muted text-muted"
                          }`}
                        />
                      </div>
                      <p className="ml-7 text-[10px] text-muted">
                        {tool.category} · {tool.difficulty}
                        {tool.available ? "" : ` — ${tool.unavailable_reason}`}
                      </p>
                    </div>
                  ))
                )}
              </div>

              <div className="mt-4 border-t border-ai-grid/40 pt-3 flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {}}
                  aria-label={`Explore ${category.label}`}
                  className="flex-1 text-xs text-ai-deep hover:bg-surface-secondary"
                >
                  Explore
                  <ChevronRightIcon size={12} className="ml-1" />
                </Button>
              </div>
            </article>
          );
        })}
      </div>

      <p className="text-[11px] uppercase tracking-wider text-muted/70 text-center mt-4">
        Connected to AQVERA&apos;s tool catalog · execution status shown per tool
      </p>
    </section>
  );
}
