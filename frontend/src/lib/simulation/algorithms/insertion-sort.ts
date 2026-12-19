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

export const insertionSortSim: SimDefinition<SortState> = {
  key: "sim-insertion-sort",
  label: "Insertion Sort",
  category: "algorithm",
  complexity: { time: "O(n^2)", space: "O(1)" },
  description:
    "Builds the sorted array one element at a time by taking each element and inserting it into its correct position among the previously sorted elements.",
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
    for (let i = 1; i < arr.length; i += 1) {
      const key = arr[i];
      let j = i - 1;
      frames.push({
        step: step + 1,
        operation: `Insert ${key} into sorted portion`,
        highlights: [String(i)],
        focus: String(i),
        comparing: null,
        swapping: null,
        state: { values: [...arr], comparing: null, swapping: null, sortedFrom: arr.length - i + 1, completed: false },
        snapshotId: `snap-${step + 1}`,
      });
      step += 1;
      while (j >= 0 && arr[j] > key) {
        arr[j + 1] = arr[j];
        step += 1;
        frames.push({
          step,
          operation: `Shift ${arr[j]} from index ${j} to ${j + 1}`,
          highlights: [String(j), String(j + 1)],
          focus: String(j),
          comparing: [j, j + 1],
          swapping: null,
          state: { values: [...arr], comparing: [j, j + 1], swapping: null, sortedFrom: arr.length - i, completed: false },
          snapshotId: `snap-${step}`,
        });
        j -= 1;
      }
      arr[j + 1] = key;
      step += 1;
      frames.push({
        step,
        operation: `Place ${key} at index ${j + 1}`,
        highlights: [String(j + 1)],
        focus: String(j + 1),
        comparing: null,
        swapping: null,
        state: { values: [...arr], comparing: null, swapping: null, sortedFrom: arr.length - i, completed: false },
        snapshotId: `snap-${step}`,
      });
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
