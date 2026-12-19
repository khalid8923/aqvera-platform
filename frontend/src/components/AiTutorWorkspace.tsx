"use client";

import { useState } from "react";
import { ChevronRightIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { ChatHeader } from "@/components/ChatHeader";
import { MessageTimeline } from "@/components/MessageTimeline";
import { Composer } from "@/components/Composer";
import { ContextPanel } from "@/components/ContextPanel";
import { cn } from "@/lib/cn";

interface AiTutorWorkspaceProps {
  className?: string;
}

const SAMPLE_MESSAGES = [
  {
    id: "sample-1",
    role: "assistant" as const,
    content:
      "Here is the step-by-step solution for **x² − 5x + 6 = 0**.\n\n**Formula:** $x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}$\n\n**Substitution:** $a = 1, b = -5, c = 6$",
    status: "complete" as const,
    created_at: new Date(Date.now() - 300000).toISOString(),
    conversation_id: 1,
  },
  {
    id: "sample-2",
    role: "user" as const,
    content: "Can you show me the graph of this parabola?",
    status: "complete" as const,
    created_at: new Date(Date.now() - 240000).toISOString(),
    conversation_id: 1,
  },
  {
    id: "sample-3",
    role: "assistant" as const,
    content:
      "Plotting $y = x^2 - 5x + 6$ as a parabola opening upward with roots at $x = 2$ and $x = 3$.\n\nVertex: $(2.5, -0.25)$",
    status: "complete" as const,
    created_at: new Date(Date.now() - 180000).toISOString(),
    conversation_id: 1,
  },
];

export function AiTutorWorkspace({ className }: AiTutorWorkspaceProps) {
  const [drawerOpen, setDrawerOpen] = useState(false);

  return (
    <div className={cn("flex flex-col h-full", className)}>
      <div className="flex-1 min-w-0 relative overflow-hidden">
        {/* Desktop: conversation + context panel side by side */}
        <div className="flex h-full lg:flex">
          <div className="flex-1 min-w-0 flex flex-col lg:border-r lg:border-border">
            <ChatHeader
              course={{
                title: "General Calculus I",
                code: "MATH 101",
                department: "Mathematics",
              }}
              conversationTitle="Calculus problem solving"
              onOpenTools={() => setDrawerOpen(true)}
            />
            <MessageTimeline messages={SAMPLE_MESSAGES} />
            <Composer />
          </div>

          <aside className="hidden lg:flex lg:w-80 lg:border-l lg:border-border">
            <ContextPanel onOpenTools={() => setDrawerOpen(true)} />
          </aside>
        </div>

        {/* Mobile: context panel as bottom sheet overlay */}
        <div
          className={cn(
            "fixed inset-0 z-40 md:hidden",
            drawerOpen ? "" : "hidden",
          )}
        >
          <div
            className="absolute inset-0 bg-overlay backdrop-blur-sm"
            onClick={() => setDrawerOpen(false)}
            aria-hidden="true"
          />
          <div
            className="absolute bottom-0 left-0 right-0 h-[75vh] md:h-auto border-t border-border bg-surface shadow-2xl rounded-t-2xl p-6 sm:p-8 animate-in slide-in-from-bottom duration-200"
          >
            <div className="flex justify-between items-center mb-5">
              <h2 className="font-editorial text-lg font-semibold text-ink">Academic tools</h2>
              <button
                type="button"
                onClick={() => setDrawerOpen(false)}
                className="flex h-9 w-9 items-center justify-center rounded-md text-muted hover:bg-surface hover:text-ink"
                aria-label="Close tools panel"
              >
                <ChevronRightIcon size={18} className="rotate-180" />
              </button>
            </div>
            <ContextPanel onOpenTools={() => setDrawerOpen(false)} />
            <p className="mt-4 text-[11px] text-muted text-center">
              Preview only · no tools integrated
            </p>
          </div>
        </div>
      </div>

      {/* Mobile: open tools library trigger */}
      <div className="lg:hidden">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setDrawerOpen(true)}
          className="absolute bottom-6 left-1/2 -translate-x-1/2 z-30"
          aria-label="Open academic tools library"
        >
          Open tools library
        </Button>
      </div>
    </div>
  );
}
