"use client";

import type { ChatMessage } from "@/lib/types";
import { MessageBubble } from "@/components/MessageBubble";
import { TutorEmptyState } from "@/components/TutorEmptyState";
import { cn } from "@/lib/cn";

interface MessageTimelineProps {
  messages: ChatMessage[];
  className?: string;
}

export function MessageTimeline({ messages, className }: MessageTimelineProps) {
  if (messages.length === 0) {
    return <TutorEmptyState className={className} />;
  }

  return (
    <div
      className={cn(
        "flex-1 min-h-0 overflow-y-auto px-5 py-6 sm:px-6 space-y-0",
        className,
      )}
    >
      {messages.map((message, index) => (
        <MessageBubble key={String(message.id)} message={message} isSample={index > 0} />
      ))}
    </div>
  );
}
