import type { SimDefinition, SimFrame } from "../types.ts";

type ArrayState = { values: number[]; lastOperation?: string };

const parseNumbers = (raw: string): number[] =>
  raw
    .split(/[,\s]+/)
    .map((token) => token.trim())
    .filter(Boolean)
    .map(Number)
    .filter((n) => !Number.isNaN(n));

const splitInput = (raw: string): [string, string | null] => {
  const semicolon = raw.indexOf(";");
  if (semicolon === -1) return [raw.trim(), null];
  return [raw.slice(0, semicolon).trim(), raw.slice(semicolon + 1).trim()];
};

const parseOperations = (raw: string | null): Array<{ op: string; args: string[] }> => {
  if (!raw) return [];
  return raw
    .split(/,/)
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const [op, ...args] = part.split(":").map((s) => s.trim());
      return { op: op.toLowerCase(), args };
    })
    .filter((item) => item.op.length > 0);
};

const applyOperation = (
  state: ArrayState,
  item: { op: string; args: string[] },
): { state: ArrayState; operation: string; highlight: string | null } => {
  const values = [...state.values];
  let operation = "";
  let highlight: string | null = null;

  if (item.op === "push" && item.args.length >= 1) {
    const value = Number(item.args[0]);
    if (Number.isNaN(value)) throw new Error(`Invalid push value: ${item.args[0]}`);
    values.push(value);
    highlight = String(values.length - 1);
    operation = `push ${value}`;
  } else if (item.op === "pop") {
    if (values.length === 0) throw new Error("Cannot pop from an empty array.");
    const removed = values.pop()!;
    highlight = String(values.length);
    operation = `pop ${removed}`;
  } else if (item.op === "insert" && item.args.length >= 2) {
    const index = Number(item.args[0]);
    const value = Number(item.args[1]);
    if (Number.isNaN(index) || Number.isNaN(value)) {
      throw new Error(`Invalid insert arguments: ${item.args.join(":")}`);
    }
    if (index < 0 || index > values.length) {
      throw new Error(`Insert index ${index} is out of range (0-${values.length}).`);
    }
    values.splice(index, 0, value);
    highlight = String(index);
    operation = `insert ${value} at index ${index}`;
  } else if (item.op === "delete" && item.args.length >= 1) {
    const index = Number(item.args[0]);
    if (Number.isNaN(index)) {
      throw new Error(`Invalid delete index: ${item.args[0]}`);
    }
    if (index < 0 || index >= values.length) {
      throw new Error(`Delete index ${index} is out of range (0-${values.length - 1}).`);
    }
    const removed = values.splice(index, 1)[0];
    highlight = String(index);
    operation = `delete index ${index} (${removed})`;
  } else if (item.op === "set" && item.args.length >= 2) {
    const index = Number(item.args[0]);
    const value = Number(item.args[1]);
    if (Number.isNaN(index) || Number.isNaN(value)) {
      throw new Error(`Invalid set arguments: ${item.args.join(":")}`);
    }
    if (index < 0 || index >= values.length) {
      throw new Error(`Set index ${index} is out of range (0-${values.length - 1}).`);
    }
    values[index] = value;
    highlight = String(index);
    operation = `set index ${index} to ${value}`;
  } else {
    throw new Error(`Unknown or malformed array operation: ${item.op}`);
  }

  return {
    state: { values, lastOperation: operation },
    operation,
    highlight,
  };
};

export const arraySim: SimDefinition<ArrayState> = {
  key: "sim-array",
  label: "Array",
  category: "data-structure",
  complexity: { time: "O(n)", space: "O(n)" },
  description:
    "A dynamic array. Add, remove, insert, and update elements by index. Highlights show the element affected by each operation.",
  placeholder: "Values: 5, 2, 9, 1\nOperations: push:7, pop, insert:1:4, delete:2, set:0:99",
  parseInput(raw: string) {
    const [valuesRaw, operationsRaw] = splitInput(raw);
    const values = parseNumbers(valuesRaw);
    if (valuesRaw.trim() !== "" && values.length === 0) {
      return { input: null, error: "Provide comma-separated numeric values (e.g. 5, 2, 9, 1)." };
    }
    const operations = parseOperations(operationsRaw);
    return { input: { values, operations }, error: null };
  },
  initialState(input: unknown): ArrayState {
    const values = Array.isArray(input) ? (input as number[]) : [];
    return { values: [...values] };
  },
  generateFrames(input: unknown): SimFrame<ArrayState>[] {
    const typed = input as { values: number[]; operations: Array<{ op: string; args: string[] }> } | null;
    const values = typed ? [...typed.values] : [];
    const operations = typed ? typed.operations : [];
    const frames: SimFrame<ArrayState>[] = [
      {
        step: 0,
        operation: "Initial array",
        highlights: [],
        focus: null,
        state: { values: [...values] },
        snapshotId: "snap-0",
      },
    ];
    let state: ArrayState = { values: [...values] };
    let step = 0;
    for (const item of operations) {
      step += 1;
      let next: { state: ArrayState; operation: string; highlight: string | null };
      try {
        next = applyOperation(state, item);
      } catch (error) {
        frames.push({
          step,
          operation: `Error: ${(error as Error).message}`,
          highlights: [],
          focus: null,
          state,
          snapshotId: `snap-${step}`,
        });
        continue;
      }
      state = next.state;
      frames.push({
        step,
        operation: next.operation,
        highlights: next.highlight === null ? [] : [next.highlight],
        focus: next.highlight,
        state: { values: [...state.values], lastOperation: next.operation },
        snapshotId: `snap-${step}`,
      });
    }
    return frames;
  },
  viewType: "array",
};
