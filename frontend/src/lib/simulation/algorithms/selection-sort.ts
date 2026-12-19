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

export const selectionSortSim: SimDefinition<SortState> = {
  key: "sim-selection-sort",
  label: "Selection Sort",
  category: "algorithm",
  complexity: { time: "O(n^2)", space: "O(1)" },
  description:
    "Repeatedly finds the smallest element in the unsorted portion and swaps it into the front. The sorted prefix grows from left to right.",
  placeholder: "5, 2, 9, 1, 5, 6",
  parseInput(raw: string) {
    const result = parseSortInput(raw);
    if ("error" in result) return { input: null, error: result.error };
    return { input: result, error: null };
  },
  initialState(input: unknown): SortState {
    const values = Array.isArray(input) ? [...(input as number[])] : [];
    return { values, comparing: null, swapping: null, sortedFrom: values.length, completed: false };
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
    const frames: SimFrame<SortState>[] = [
      {
        step: 0,
        operation: `Unsorted: ${values.join(", ")}`,
        highlights: [],
        focus: null,
        state: { values: [...values], comparing: null, swapping: null, sortedFrom: values.length, completed: false },
        snapshotId: "snap-0",
      },
    ];
    const arr = [...values];
    let step = 0;
    for (let i = 0; i < arr.length; i += 1) {
      let minIndex = i;
      for (let j = i + 1; j < arr.length; j += 1) {
        step += 1;
        if (arr[j] < arr[minIndex]) minIndex = j;
        frames.push({
          step,
          operation: `Compare index ${j} (${arr[j]}) with current minimum index ${minIndex} (${arr[minIndex]})`,
          highlights: [String(minIndex), String(j)],
          focus: null,
          comparing: [minIndex, j],
          swapping: null,
          state: { values: [...arr], comparing: [minIndex, j], swapping: null, sortedFrom: arr.length - i, completed: false },
          snapshotId: `snap-${step}`,
        });
      }
      if (minIndex !== i) {
        step += 1;
        [arr[i], arr[minIndex]] = [arr[minIndex], arr[i]];
        frames.push({
          step,
          operation: `Swap index ${i} and ${minIndex}`,
          highlights: [String(i), String(minIndex)],
          focus: null,
          comparing: null,
          swapping: [i, minIndex],
          state: { values: [...arr], comparing: null, swapping: [i, minIndex], sortedFrom: arr.length - i - 1, completed: false },
          snapshotId: `snap-${step}`,
        });
      }
    }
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
