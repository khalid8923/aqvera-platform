import type { SimDefinition, SimFrame } from "../types.ts";

type StackState = { stack: number[] };

const parseTokens = (raw: string): string[] =>
  raw.split(/[,\s;]+/).map((t) => t.trim()).filter(Boolean);

const parseStackOps = (raw: string): Array<{ op: string; value?: number }> => {
  const items: Array<{ op: string; value?: number }> = [];
  for (const token of parseTokens(raw)) {
    const upper = token.toUpperCase();
    if (upper.startsWith("PUSH:")) {
      const value = Number(token.slice(5));
      if (Number.isNaN(value)) throw new Error(`Invalid push value: ${token}`);
      items.push({ op: "push", value });
    } else if (upper === "POP") {
      items.push({ op: "pop" });
    } else {
      throw new Error(`Unknown stack operation: ${token}. Use PUSH:n or POP.`);
    }
  }
  return items;
};

export const stackSim: SimDefinition<StackState> = {
  key: "sim-stack",
  label: "Stack",
  category: "data-structure",
  complexity: { time: "O(1)", space: "O(n)" },
  description:
    "LIFO stack. Push values onto the top and pop from the top. The rightmost element is the stack top.",
  placeholder: "PUSH:5, PUSH:3, PUSH:2, POP, PUSH:4, POP",
  parseInput(raw: string) {
    if (!raw.trim()) {
      return { input: [], error: null };
    }
    try {
      const operations = parseStackOps(raw);
      return { input: operations, error: null };
    } catch (error) {
      return { input: null, error: (error as Error).message };
    }
  },
  initialState(input: unknown): StackState {
    return { stack: [] };
  },
  generateFrames(input: unknown): SimFrame<StackState>[] {
    const operations = (Array.isArray(input) ? input : []) as Array<{
      op: string;
      value?: number;
    }>;
    const frames: SimFrame<StackState>[] = [
      {
        step: 0,
        operation: "Empty stack",
        highlights: [],
        focus: null,
        state: { stack: [] },
        snapshotId: "snap-0",
      },
    ];
    const stack: number[] = [];
    let step = 0;
    for (const item of operations) {
      step += 1;
      let highlight: string | null = null;
      let operation = "";
      try {
        if (item.op === "push" && item.value !== undefined) {
          stack.push(item.value);
          highlight = String(stack.length - 1);
          operation = `push ${item.value}`;
        } else if (item.op === "pop") {
          if (stack.length === 0) throw new Error("Cannot pop from an empty stack.");
          const removed = stack.pop()!;
          highlight = String(stack.length);
          operation = `pop ${removed}`;
        } else {
          throw new Error(`Unknown operation: ${item.op}`);
        }
      } catch (error) {
        frames.push({
          step,
          operation: `Error: ${(error as Error).message}`,
          highlights: [],
          focus: null,
          state: { stack: [...stack] },
          snapshotId: `snap-${step}`,
        });
        continue;
      }
      frames.push({
        step,
        operation,
        highlights: highlight === null ? [] : [highlight],
        focus: highlight,
        state: { stack: [...stack] },
        snapshotId: `snap-${step}`,
      });
    }
    return frames;
  },
  viewType: "stack",
};
