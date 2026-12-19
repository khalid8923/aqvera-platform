import type { SimDefinition, SimFrame } from "../types.ts";

type SortState = {
  values: number[];
  comparing: [number, number] | null;
  swapping: [number, number] | null;
  sortedFrom: number;
  completed: boolean;
};

const parseSortInput = (raw: string): number[] | { error: string } => {
  const values = raw
    .split(/[,\s]+/)
    .map((t) => t.trim())
    .filter(Boolean)
    .map(Number)
    .filter((n) => !Number.isNaN(n));
  if (raw.trim() !== "" && values.length === 0) {
    return { error: "Provide comma-separated numeric values (e.g. 5, 2, 9, 1, 5, 6)." };
  }
  return values;
};

const record = (frames: SimFrame<SortState>[], step: number, arr: number[], operation: string, comparing: [number, number] | null, swapping: [number, number] | null): number => {
  step += 1;
  frames.push({
    step,
    operation,
    highlights: comparing ? [String(comparing[0]), String(comparing[1])] : swapping ? [String(swapping[0]), String(swapping[1])] : [],
    focus: null,
    comparing,
    swapping,
    state: { values: [...arr], comparing, swapping, sortedFrom: 0, completed: false },
    snapshotId: `snap-${step}`,
  });
  return step;
};

export const quickSortSim: SimDefinition<SortState> = {
  key: "sim-quick-sort",
  label: "Quick Sort",
  category: "algorithm",
  complexity: { time: "O(n log n)", space: "O(log n)" },
  description:
    "Divide-and-conquer: picks a pivot, partitions the array so smaller elements go left and larger go right, then recursively sorts the two sides.",
  placeholder: "5, 2, 9, 1, 5, 6",
  parseInput(raw: string) {
    const result = parseSortInput(raw);
    if ("error" in result) return { input: null, error: result.error };
    return { input: result, error: null };
  },
  initialState(input: unknown): SortState {
    const values = Array.isArray(input) ? [...(input as number[])] : [];
    return { values, comparing: null, swapping: null, sortedFrom: 0, completed: false };
  },
  generateFrames(input: unknown): SimFrame<SortState>[] {
    let values: number[];
    if (Array.isArray(input)) {
      values = [...(input as number[])];
    } else {
      const parsed = parseSortInput(input as string);
      if ("error" in parsed) {
        return [
          {
            step: 0,
            operation: `Error: ${parsed.error}`,
            highlights: [],
            focus: null,
            state: { values: [], comparing: null, swapping: null, sortedFrom: 0, completed: true },
            snapshotId: "snap-0",
          },
        ];
      }
      values = parsed;
    }
    const arr = [...values];
    const frames: SimFrame<SortState>[] = [
      {
        step: 0,
        operation: `Unsorted: ${arr.join(", ")}`,
        highlights: [],
        focus: null,
        comparing: null,
        swapping: null,
        state: { values: [...arr], comparing: null, swapping: null, sortedFrom: 0, completed: false },
        snapshotId: "snap-0",
      },
    ];
    let step = 0;

    const partition = (left: number, right: number): number => {
      const pivot = arr[right];
      let i = left;
      step = record(frames, step, arr, `Partition: pivot ${pivot} at index ${right}`, null, [right]);
      for (let j = left; j < right; j += 1) {
        step = record(frames, step, arr, `Compare ${arr[j]} with pivot ${pivot}`, [j, right], null);
        if (arr[j] <= pivot) {
          if (i !== j) {
            [arr[i], arr[j]] = [arr[j], arr[i]];
          }
          step = record(frames, step, arr, `Swap ${arr[i]} and ${arr[j]}`, null, [i, j]);
          i += 1;
        }
      }
      if (i !== right) {
        [arr[i], arr[right]] = [arr[right], arr[i]];
      }
      step = record(frames, step, arr, `Pivot ${pivot} placed at index ${i}`, null, [i]);
      return i;
    };

    const sortRange = (left: number, right: number) => {
      if (left < right) {
        const pivotIndex = partition(left, right);
        sortRange(left, pivotIndex - 1);
        sortRange(pivotIndex + 1, right);
      }
    };

    sortRange(0, arr.length - 1);
    step += 1;
    frames.push({
      step,
      operation: `Sorted: ${arr.join(", ")}`,
      highlights: [],
      focus: null,
      comparing: null,
      swapping: null,
      state: { values: [...arr], comparing: null, swapping: null, sortedFrom: 0, completed: true },
      snapshotId: `snap-${step}`,
    });
    return frames;
  },
  viewType: "array",
};
