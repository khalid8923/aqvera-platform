import type { SimDefinition, SimFrame } from "../types.ts";

type LinkedListState = { nodes: number[] };

const parseListValues = (raw: string): number[] =>
  raw
    .split(/[,\s]+/)
    .map((t) => t.trim())
    .filter(Boolean)
    .map(Number)
    .filter((n) => !Number.isNaN(n));

const parseListOps = (raw: string | null): Array<{ op: string; args: string[] }> => {
  if (!raw) return [];
  return raw
    .split(/[,\n;]+/)
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const [op, ...args] = part.split(":").map((s) => s.trim());
      return { op: op.toLowerCase(), args };
    })
    .filter((item) => item.op.length > 0);
};

const applyListOp = (
  nodes: number[],
  item: { op: string; args: string[] },
): { nodes: number[]; operation: string; highlight: string | null } => {
  const next = [...nodes];
  let operation = "";
  let highlight: string | null = null;

  if (item.op === "insert" && item.args.length >= 2) {
    const index = Number(item.args[0]);
    const value = Number(item.args[1]);
    if (Number.isNaN(index) || Number.isNaN(value)) {
      throw new Error(`Invalid insert arguments: ${item.args.join(":")}`);
    }
    if (index < 0 || index > next.length) {
      throw new Error(`Insert index ${index} is out of range (0-${next.length}).`);
    }
    next.splice(index, 0, value);
    highlight = String(index);
    operation = `insert ${value} at node ${index}`;
  } else if (item.op === "delete" && item.args.length >= 1) {
    const index = Number(item.args[0]);
    if (Number.isNaN(index)) throw new Error(`Invalid delete index: ${item.args[0]}`);
    if (index < 0 || index >= next.length) {
      throw new Error(`Delete index ${index} is out of range (0-${next.length - 1}).`);
    }
    const removed = next.splice(index, 1)[0];
    highlight = String(index);
    operation = `delete node ${index} (${removed})`;
  } else if (item.op === "reverse") {
    next.reverse();
    highlight = null;
    operation = "reverse list";
  } else if (item.op === "append" && item.args.length >= 1) {
    const value = Number(item.args[0]);
    if (Number.isNaN(value)) throw new Error(`Invalid append value: ${item.args[0]}`);
    next.push(value);
    highlight = String(next.length - 1);
    operation = `append ${value}`;
  } else if (item.op === "prepend" && item.args.length >= 1) {
    const value = Number(item.args[0]);
    if (Number.isNaN(value)) throw new Error(`Invalid prepend value: ${item.args[0]}`);
    next.unshift(value);
    highlight = String(0);
    operation = `prepend ${value}`;
  } else {
    throw new Error(`Unknown or malformed linked-list operation: ${item.op}`);
  }

  return { nodes: next, operation, highlight };
};

export const linkedListSim: SimDefinition<LinkedListState> = {
  key: "sim-linked-list",
  label: "Singly Linked List",
  category: "data-structure",
  complexity: { time: "O(n)", space: "O(n)" },
  description:
    "Singly linked list. Insert, delete, reverse, append, and prepend nodes. Each node links to the next.",
  placeholder: "Values: 1, 2, 3\nOperations: insert:1:9, delete:2, reverse, append:5, prepend:0",
  parseInput(raw: string) {
    const semicolon = raw.indexOf(";");
    const valuesRaw = semicolon === -1 ? raw : raw.slice(0, semicolon);
    const operationsRaw = semicolon === -1 ? null : raw.slice(semicolon + 1);
    const values = parseListValues(valuesRaw.trim());
    if (valuesRaw.trim() !== "" && values.length === 0) {
      return { input: null, error: "Provide comma-separated numeric values (e.g. 1, 2, 3)." };
    }
    try {
      const operations = parseListOps(operationsRaw);
      return { input: { values, operations }, error: null };
    } catch (error) {
      return { input: null, error: (error as Error).message };
    }
  },
  initialState(input: unknown): LinkedListState {
    const values = input && typeof input === "object" && "values" in input
      ? (input as { values: number[] }).values
      : [];
    return { nodes: [...values] };
  },
  generateFrames(input: unknown): SimFrame<LinkedListState>[] {
    const typed = input as { values: number[]; operations: Array<{ op: string; args: string[] }> } | null;
    const nodes = typed ? [...typed.values] : [];
    const operations = typed ? typed.operations : [];
    const frames: SimFrame<LinkedListState>[] = [
      {
        step: 0,
        operation: "Initial linked list",
        highlights: [],
        focus: null,
        state: { nodes: [...nodes] },
        snapshotId: "snap-0",
      },
    ];
    let state: number[] = [...nodes];
    let step = 0;
    for (const item of operations) {
      step += 1;
      let result: { nodes: number[]; operation: string; highlight: string | null };
      try {
        result = applyListOp(state, item);
      } catch (error) {
        frames.push({
          step,
          operation: `Error: ${(error as Error).message}`,
          highlights: [],
          focus: null,
          state: { nodes: [...state] },
          snapshotId: `snap-${step}`,
        });
        continue;
      }
      state = result.nodes;
      frames.push({
        step,
        operation: result.operation,
        highlights: result.highlight === null ? [] : [result.highlight],
        focus: result.highlight,
        state: { nodes: [...state] },
        snapshotId: `snap-${step}`,
      });
    }
    return frames;
  },
  viewType: "linked-list",
};
