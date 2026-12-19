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

export const bubbleSortSim: SimDefinition<SortState> = {
  key: "sim-bubble-sort",
  label: "Bubble Sort",
  category: "algorithm",
  complexity: { time: "O(n^2)", space: "O(1)" },
  description:
    "Repeatedly steps through the list, compares adjacent elements, and swaps them if they are in the wrong order. Larger values bubble toward the end.",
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
      for (let j = 0; j < arr.length - i - 1; j += 1) {
        step += 1;
        let swapped = false;
        if (arr[j] > arr[j + 1]) {
          [arr[j], arr[j + 1]] = [arr[j + 1], arr[j]];
          swapped = true;
        }
        frames.push({
          step,
          operation: `Compare ${arr[j]} and ${arr[j + 1]}${swapped ? " — swapped" : ""}`,
          highlights: [String(j), String(j + 1)],
          focus: null,
          comparing: [j, j + 1],
          swapping: swapped ? [j, j + 1] : null,
          state: { values: [...arr], comparing: [j, j + 1], swapping: swapped ? [j, j + 1] : null, sortedFrom: arr.length - i, completed: false },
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
