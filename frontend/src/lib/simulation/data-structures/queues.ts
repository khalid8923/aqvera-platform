import type { SimDefinition, SimFrame } from "../types.ts";

type QueueState = { queue: number[] };

const parseQueueOps = (raw: string): Array<{ op: string; value?: number }> => {
  const items: Array<{ op: string; value?: number }> = [];
  for (const token of raw.split(/[,\s;]+/).map((t) => t.trim()).filter(Boolean)) {
    const upper = token.toUpperCase();
    if (upper.startsWith("ENQUEUE:")) {
      const value = Number(token.slice(8));
      if (Number.isNaN(value)) throw new Error(`Invalid enqueue value: ${token}`);
      items.push({ op: "enqueue", value });
    } else if (upper === "DEQUEUE") {
      items.push({ op: "dequeue" });
    } else {
      throw new Error(`Unknown queue operation: ${token}. Use ENQUEUE:n or DEQUEUE.`);
    }
  }
  return items;
};

export const queueSim: SimDefinition<QueueState> = {
  key: "sim-queue",
  label: "Queue",
  category: "data-structure",
  complexity: { time: "O(1)", space: "O(n)" },
  description:
    "FIFO queue. Enqueue adds to the rear; dequeue removes from the front. The leftmost element is the front.",
  placeholder: "ENQUEUE:5, ENQUEUE:3, DEQUEUE, ENQUEUE:2, DEQUEUE, DEQUEUE",
  parseInput(raw: string) {
    if (!raw.trim()) {
      return { input: [], error: null };
    }
    try {
      const operations = parseQueueOps(raw);
      return { input: operations, error: null };
    } catch (error) {
      return { input: null, error: (error as Error).message };
    }
  },
  initialState(input: unknown): QueueState {
    return { queue: [] };
  },
  generateFrames(input: unknown): SimFrame<QueueState>[] {
    const operations = (Array.isArray(input) ? input : []) as Array<{
      op: string;
      value?: number;
    }>;
    const frames: SimFrame<QueueState>[] = [
      {
        step: 0,
        operation: "Empty queue",
        highlights: [],
        focus: null,
        state: { queue: [] },
        snapshotId: "snap-0",
      },
    ];
    const queue: number[] = [];
    let step = 0;
    for (const item of operations) {
      step += 1;
      let highlight: string | null = null;
      let operation = "";
      try {
        if (item.op === "enqueue" && item.value !== undefined) {
          queue.push(item.value);
          highlight = String(queue.length - 1);
          operation = `enqueue ${item.value}`;
        } else if (item.op === "dequeue") {
          if (queue.length === 0) throw new Error("Cannot dequeue from an empty queue.");
          const removed = queue.shift()!;
          highlight = String(0);
          operation = `dequeue ${removed}`;
        } else {
          throw new Error(`Unknown operation: ${item.op}`);
        }
      } catch (error) {
        frames.push({
          step,
          operation: `Error: ${(error as Error).message}`,
          highlights: [],
          focus: null,
          state: { queue: [...queue] },
          snapshotId: `snap-${step}`,
        });
        continue;
      }
      frames.push({
        step,
        operation,
        highlights: highlight === null ? [] : [highlight],
        focus: highlight,
        state: { queue: [...queue] },
        snapshotId: `snap-${step}`,
      });
    }
    return frames;
  },
  viewType: "queue",
};
