import type { SimDefinition, SimFrame } from "../types.ts";

type BinarySearchState = {
  values: number[];
  target: number;
  low: number;
  high: number;
  mid: number | null;
  foundIndex: number | null;
  completed: boolean;
  comparisons: number;
};

const parseSearchInput = (raw: string): { values: number[]; target: number } | { error: string } => {
  const semicolon = raw.indexOf(";");
  const valuesRaw = semicolon === -1 ? raw : raw.slice(0, semicolon);
  const targetRaw = semicolon === -1 ? null : raw.slice(semicolon + 1);
  const values = valuesRaw
    .split(/[,\s]+/)
    .map((t) => t.trim())
    .filter(Boolean)
    .map(Number)
    .filter((n) => !Number.isNaN(n));
  if (valuesRaw.trim() !== "" && values.length === 0) {
    return { error: "Provide comma-separated numeric values (e.g. 1, 3, 5, 7, 9)." };
  }
  const target = targetRaw ? Number(targetRaw.trim()) : NaN;
  if (targetRaw === null || targetRaw.trim() === "" || Number.isNaN(target)) {
    return { error: "Provide a target number after a semicolon (e.g. 1, 3, 5, 7, 9; 5)." };
  }
  return { values, target };
};

export const binarySearchSim: SimDefinition<BinarySearchState> = {
  key: "sim-binary-search",
  label: "Binary Search",
  category: "algorithm",
  complexity: { time: "O(log n)", space: "O(1)" },
  description:
    "Repeatedly splits the sorted search range in half. Compares the middle element, then discards the half that cannot contain the target. Requires sorted input (sorted automatically).",
  placeholder: "1, 3, 5, 7, 9, 11, 13; 9",
  parseInput(raw: string) {
    const result = parseSearchInput(raw);
    if ("error" in result) return { input: null, error: result.error };
    return { input: result, error: null };
  },
  initialState(input: unknown): BinarySearchState {
    const typed = input as { values: number[]; target: number } | null;
    const values = typed ? [...typed.values].sort((a, b) => a - b) : [];
    return {
      values,
      target: typed ? typed.target : 0,
      low: 0,
      high: Math.max(0, values.length - 1),
      mid: null,
      foundIndex: null,
      completed: false,
      comparisons: 0,
    };
  },
  generateFrames(input: unknown): SimFrame<BinarySearchState>[] {
    const typed = input as { values: number[]; target: number } | null;
    const values = typed ? [...typed.values].sort((a, b) => a - b) : [];
    const target = typed ? typed.target : 0;
    const frames: SimFrame<BinarySearchState>[] = [
      {
        step: 0,
        operation: `Sorted input: ${values.join(", ")}. Searching for target ${target}`,
        highlights: [],
        focus: null,
        state: { values, target, low: 0, high: Math.max(0, values.length - 1), mid: null, foundIndex: null, completed: false, comparisons: 0 },
        snapshotId: "snap-0",
      },
    ];
    let low = 0;
    let high = values.length - 1;
    let foundIndex: number | null = null;
    let comparisons = 0;
    let step = 0;
    while (low <= high) {
      step += 1;
      comparisons += 1;
      const mid = Math.floor((low + high) / 2);
      frames.push({
        step,
        operation: `low=${low}, mid=${mid} (value ${values[mid]}), high=${high}`,
        highlights: [String(mid)],
        focus: String(mid),
        state: { values, target, low, high, mid, foundIndex: null, completed: false, comparisons },
        snapshotId: `snap-${step}`,
      });
      if (values[mid] === target) {
        foundIndex = mid;
        frames.push({
          step: step + 1,
          operation: `Found target ${target} at index ${mid}`,
          highlights: [String(mid)],
          focus: String(mid),
          state: { values, target, low, high, mid, foundIndex: mid, completed: true, comparisons },
          snapshotId: `snap-${step + 1}`,
        });
        step += 1;
        break;
      }
      if (values[mid] < target) {
        low = mid + 1;
      } else {
        high = mid - 1;
      }
    }
    if (foundIndex === null) {
      step += 1;
      frames.push({
        step,
        operation: `Target ${target} is not present in the array`,
        highlights: [],
        focus: null,
        state: { values, target, low, high, mid: null, foundIndex: null, completed: true, comparisons },
        snapshotId: `snap-${step}`,
      });
    }
    return frames;
  },
  viewType: "array",
};
