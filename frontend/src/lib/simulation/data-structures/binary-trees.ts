import type { SimDefinition, SimFrame } from "../types.ts";

type TreeState = { values: number[] };

const parseTreeValues = (raw: string): number[] =>
  raw
    .split(/[,\s]+/)
    .map((t) => t.trim())
    .filter(Boolean)
    .map(Number)
    .filter((n) => !Number.isNaN(n));

const parseTreeOps = (raw: string | null): Array<{ op: string; value: number }> => {
  if (!raw) return [];
  return raw
    .split(/[,\n;]+/)
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const [op, valueRaw] = part.split(":").map((s) => s.trim());
      const value = Number(valueRaw);
      if (!op || Number.isNaN(value)) {
        throw new Error(`Invalid tree operation: ${part}. Use INSERT:n or DELETE:n.`);
      }
      return { op: op.toLowerCase(), value };
    })
    .filter((item) => item.op === "insert" || item.op === "delete");
};

export const binaryTreeSim: SimDefinition<TreeState> = {
  key: "sim-binary-tree",
  label: "Binary Tree",
  category: "data-structure",
  complexity: { time: "O(n)", space: "O(n)" },
  description:
    "Binary tree filled in level order (complete tree). Each new value fills the next available position left to right, top to bottom.",
  placeholder: "INSERT:5, INSERT:3, INSERT:7, INSERT:2, INSERT:4, DELETE:3",
  parseInput(raw: string) {
    if (!raw.trim()) {
      return { input: { values: [], operations: [] }, error: null };
    }
    const semicolon = raw.indexOf(";");
    const valuesRaw = semicolon === -1 ? raw : raw.slice(0, semicolon);
    const operationsRaw = semicolon === -1 ? null : raw.slice(semicolon + 1);
    const values = parseTreeValues(valuesRaw.trim());
    if (valuesRaw.trim() !== "" && values.length === 0) {
      return { input: null, error: "Provide comma-separated numeric values (e.g. 5, 3, 7, 2, 4)." };
    }
    try {
      const operations = parseTreeOps(operationsRaw);
      return { input: { values, operations }, error: null };
    } catch (error) {
      return { input: null, error: (error as Error).message };
    }
  },
  initialState(input: unknown): TreeState {
    const values = input && typeof input === "object" && "values" in input
      ? (input as { values: number[] }).values
      : [];
    return { values: [...values] };
  },
  generateFrames(input: unknown): SimFrame<TreeState>[] {
    const typed = input as { values: number[]; operations: Array<{ op: string; value: number }> } | null;
    const values = typed ? [...typed.values] : [];
    const operations = typed ? typed.operations : [];
    const frames: SimFrame<TreeState>[] = [
      {
        step: 0,
        operation: "Initial binary tree",
        highlights: [],
        focus: null,
        state: { values: [...values] },
        snapshotId: "snap-0",
      },
    ];
    const state = [...values];
    let step = 0;
    for (const item of operations) {
      step += 1;
      let highlight: string | null = null;
      let operation = "";
      try {
        if (item.op === "insert") {
          state.push(item.value);
          highlight = String(state.length - 1);
          operation = `insert ${item.value}`;
        } else if (item.op === "delete") {
          const index = state.indexOf(item.value);
          if (index === -1) throw new Error(`Value ${item.value} is not in the tree.`);
          const removed = state.splice(index, 1)[0];
          highlight = String(index);
          operation = `delete ${removed}`;
        }
      } catch (error) {
        frames.push({
          step,
          operation: `Error: ${(error as Error).message}`,
          highlights: [],
          focus: null,
          state: { values: [...state] },
          snapshotId: `snap-${step}`,
        });
        continue;
      }
      frames.push({
        step,
        operation,
        highlights: highlight === null ? [] : [highlight],
        focus: highlight,
        state: { values: [...state] },
        snapshotId: `snap-${step}`,
      });
    }
    return frames;
  },
  viewType: "binary-tree",
};
