"use client";

import { SectionIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { cn } from "@/lib/cn";

type AIPathLevel = "foundation" | "intermediate" | "advanced";

interface AIPath {
  id: string;
  label: string;
  description: string;
  iconId: string;
  level: AIPathLevel;
  toolCount: number;
}

const AI_PATHS: AIPath[] = [
  {
    id: "ai-engineering-foundations",
    label: "AI Engineering Foundations",
    description: "AI system architecture, foundation models, model providers, inference fundamentals, and the AI application lifecycle.",
    iconId: "ChipIcon",
    level: "foundation",
    toolCount: 5,
  },
  {
    id: "llms-foundation-models",
    label: "LLMs & Foundation Models",
    description: "LLM architecture, tokens, context windows, generation parameters, system/developer/user instructions, model selection.",
    iconId: "BrainCircuitIcon",
    level: "foundation",
    toolCount: 5,
  },
  {
    id: "prompt-context-engineering",
    label: "Prompt & Context Engineering",
    description: "Prompt design, system prompt architecture, instruction hierarchy, few-shot prompting, context window management.",
    iconId: "NeuralNodeIcon",
    level: "foundation",
    toolCount: 5,
  },
  {
    id: "structured-outputs-tool-calling",
    label: "Structured Outputs & Tool Calling",
    description: "JSON Schema, function calling, tool definitions, execution lifecycle, argument validation, multi-tool workflows.",
    iconId: "ConnectionIcon",
    level: "intermediate",
    toolCount: 5,
  },
  {
    id: "rag-knowledge-systems",
    label: "RAG & Knowledge Systems",
    description: "Document ingestion, chunking, embeddings, vector databases, semantic search, hybrid retrieval, reranking, grounded generation.",
    iconId: "NeuralNodeIcon",
    level: "intermediate",
    toolCount: 6,
  },
  {
    id: "ai-agents-agentic-systems",
    label: "AI Agents & Agentic Systems",
    description: "Agent architecture, planning, tool use, memory, state management, multi-agent systems, human approval, safety.",
    iconId: "RobotIcon",
    level: "intermediate",
    toolCount: 6,
  },
  {
    id: "multimodal-ai-engineering",
    label: "Multimodal AI Engineering",
    description: "Image understanding, vision-language models, OCR, speech-to-text, text-to-speech, audio generation, video understanding.",
    iconId: "ChipIcon",
    level: "advanced",
    toolCount: 5,
  },
  {
    id: "ai-evaluation-reliability",
    label: "AI Evaluation & Reliability",
    description: "Evaluation datasets, response quality, groundedness, retrieval quality, hallucination analysis, regression testing, reliability metrics.",
    iconId: "BrainCircuitIcon",
    level: "advanced",
    toolCount: 5,
  },
  {
    id: "ai-security-responsible-ai",
    label: "AI Security & Responsible AI",
    description: "Prompt injection, sensitive data exposure, insecure output handling, tool permission boundaries, data privacy, threat modeling.",
    iconId: "ChipIcon",
    level: "advanced",
    toolCount: 5,
  },
  {
    id: "ai-deployment-operations",
    label: "AI Deployment & Operations",
    description: "AI backend architecture, API development, model serving, inference optimization, observability, token/cost monitoring, production monitoring.",
    iconId: "RobotIcon",
    level: "advanced",
    toolCount: 4,
  },
];

const LEVEL_TONE: Record<AIPathLevel, "neutral" | "warm" | "outline" | "baby-blue"> = {
  foundation: "neutral",
  intermediate: "baby-blue",
  advanced: "neutral",
};

const LEVEL_CLASS: Record<AIPathLevel, string> = {
  foundation: "bg-ai-fill text-white border-ai",
  intermediate: "bg-baby-blue text-baby-blue-text border-baby-blue/40",
  advanced: "bg-violet-fill text-white border-violet",
};

interface AISystemsLearningPathsProps {
  className?: string;
  onSelectPath: (id: string) => void;
  selectedPath?: string | null;
}

export function AISystemsLearningPaths({
  className,
  onSelectPath,
  selectedPath,
}: AISystemsLearningPathsProps) {
  return (
    <section className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between gap-3 mb-2">
        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-ai-deep">
          AI Systems learning paths
        </span>
        <Badge tone="neutral">{AI_PATHS.length} paths</Badge>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {AI_PATHS.map((path) => {
          const isSelected = selectedPath === path.id;
          return (
            <button
              key={path.id}
              type="button"
              onClick={() => void onSelectPath(path.id)}
              aria-pressed={isSelected}
              className={cn(
                "group relative flex flex-col items-start justify-between rounded-xl border p-4 transition-colors cursor-pointer",
                isSelected
                  ? "border-ai bg-ai-light/30"
                  : "border-border bg-surface hover:border-ai/60 hover:shadow-sm",
              )}
            >
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg">
                <SectionIcon id={path.iconId} size={18} className="text-ai-deep" />
              </div>
              <div className="mt-3 flex-1 min-w-0">
                <h4 className="font-medium text-ink leading-snug group-hover:text-ai-deep">
                  {path.label}
                </h4>
                <p className="mt-1 text-[11px] leading-relaxed text-muted line-clamp-2">
                  {path.description}
                </p>
              </div>
              <div className="mt-3 w-full flex items-center justify-between gap-2">
                <Badge
                  tone={LEVEL_TONE[path.level]}
                  className={cn(
                    LEVEL_CLASS[path.level],
                    isSelected ? "bg-ai-fill text-white border-ai" : "",
                  )}
                >
                  {path.level.charAt(0).toUpperCase() + path.level.slice(1)}
                </Badge>
                <div className="w-px h-5 bg-border/40" aria-hidden="true" />
                <span className="text-[10px] uppercase tracking-tighter text-muted">
                  {path.toolCount} tools
                </span>
              </div>
            </button>
          );
        })}
      </div>

      <p className="text-[11px] uppercase tracking-wider text-muted/70 text-center mt-3">
        Select a path to begin the required adaptive assessment.
      </p>
    </section>
  );
}
