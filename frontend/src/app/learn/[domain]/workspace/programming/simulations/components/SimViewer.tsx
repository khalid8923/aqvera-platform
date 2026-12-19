"use client";

import * as React from "react";
import { ArrayViewer } from "./ArrayViewer";
import { StackQueueViewer } from "./StackQueueViewer";
import { LinkedListViewer } from "./LinkedListViewer";
import { BinaryTreeViewer } from "./BinaryTreeViewer";
import { BinarySearchTreeViewer } from "./BinarySearchTreeViewer";
import { GraphViewer } from "./GraphViewer";
import type { SimDefinition, SimFrame } from "@/lib/simulation";

interface SimViewerProps {
  definition: SimDefinition;
  state: unknown;
  frame: SimFrame | null;
}

const VIEWERS: Record<string, React.ComponentType<{ state: unknown; frame: SimFrame | null }>> = {
  array: ArrayViewer,
  stack: StackQueueViewer,
  queue: StackQueueViewer,
  "linked-list": LinkedListViewer,
  "binary-tree": BinaryTreeViewer,
  "binary-search-tree": BinarySearchTreeViewer,
  graph: GraphViewer,
};

export function SimViewer({ definition, state, frame }: SimViewerProps) {
  const Viewer = VIEWERS[definition.viewType];
  if (!Viewer) {
    return (
      <div className="bg-surface border border-border rounded-lg p-10 text-center flex flex-col items-center justify-center min-h-[200px]">
        <p className="text-muted">No viewer available for {definition.viewType}.</p>
      </div>
    );
  }
  if (definition.viewType === "stack" || definition.viewType === "queue") {
    return <Viewer state={state} frame={frame} orientation={definition.viewType as "stack" | "queue"} />;
  }
  return <Viewer state={state} frame={frame} />;
}
