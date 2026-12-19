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
    highlights: comparing ? [String(comparing[0]), String(comparing[1])] : swapping ? [String(swapping[0])] : [],
    focus: null,
    comparing,
    swapping,
    state: { values: [...arr], comparing, swapping, sortedFrom: 0, completed: false },
    snapshotId: `snap-${step}`,
  });
  return step;
};

export const mergeSortSim: SimDefinition<SortState> = {
  key: "sim-merge-sort",
  label: "Merge Sort",
  category: "algorithm",
  complexity: { time: "O(n log n)", space: "O(n)" },
  description:
    "Divide-and-conquer: recursively splits the array in half, sorts each half, then merges the sorted halves back together.",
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

    const merge = (left: number, mid: number, right: number) => {
      const leftPart = arr.slice(left, mid + 1);
      const rightPart = arr.slice(mid + 1, right + 1);
      let i = 0;
      let j = 0;
      let k = left;
      while (i < leftPart.length && j < rightPart.length) {
        step = record(frames, step, arr, `Merge: compare ${leftPart[i]} and ${rightPart[j]}`, [left + i, mid + 1 + j], null);
        if (leftPart[i] <= rightPart[j]) {
          arr[k] = leftPart[i];
          i += 1;
        } else {
          arr[k] = rightPart[j];
          j += 1;
        }
        step = record(frames, step, arr, `Merge: place ${arr[k]} at index ${k}`, null, [k]);
        k += 1;
      }
      while (i < leftPart.length) {
        arr[k] = leftPart[i];
        step = record(frames, step, arr, `Merge: place remaining ${leftPart[i]} at index ${k}`, null, [k]);
        i += 1;
        k += 1;
      }
      while (j < rightPart.length) {
        arr[k] = rightPart[j];
        step = record(frames, step, arr, `Merge: place remaining ${rightPart[j]} at index ${k}`, null, [k]);
        j += 1;
        k += 1;
      }
    };

    const sortRange = (left: number, right: number) => {
      if (left >= right) return;
      const mid = Math.floor((left + right) / 2);
      sortRange(left, mid);
      sortRange(mid + 1, right);
      merge(left, mid, right);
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
