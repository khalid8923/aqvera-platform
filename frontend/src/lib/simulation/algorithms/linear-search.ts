import type { SimDefinition, SimFrame } from "../types.ts";

type SearchState = {
  values: number[];
  target: number;
  checkedIndex: number | null;
  foundIndex: number | null;
  completed: boolean;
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
    return { error: "Provide comma-separated numeric values (e.g. 5, 2, 9, 1)." };
  }
  const target = targetRaw ? Number(targetRaw.trim()) : NaN;
  if (targetRaw === null || targetRaw.trim() === "" || Number.isNaN(target)) {
    return { error: "Provide a target number after a semicolon (e.g. 5, 2, 9, 1; 9)." };
  }
  return { values, target };
};

export const linearSearchSim: SimDefinition<SearchState> = {
  key: "sim-linear-search",
  label: "Linear Search",
  category: "algorithm",
  complexity: { time: "O(n)", space: "O(1)" },
  description:
    "Checks each element from left to right until the target is found or the array is exhausted. Highlights the element currently being compared.",
  placeholder: "5, 2, 9, 1, 5, 6; 9",
  parseInput(raw: string) {
    const result = parseSearchInput(raw);
    if ("error" in result) return { input: null, error: result.error };
    return { input: result, error: null };
  },
  initialState(input: unknown): SearchState {
    const typed = input as { values: number[]; target: number } | null;
    return {
      values: typed ? [...typed.values] : [],
      target: typed ? typed.target : 0,
      checkedIndex: null,
      foundIndex: null,
      completed: false,
    };
  },
  generateFrames(input: unknown): SimFrame<SearchState>[] {
    const typed = input as { values: number[]; target: number } | null;
    const values = typed ? [...typed.values] : [];
    const target = typed ? typed.target : 0;
    const frames: SimFrame<SearchState>[] = [
      {
        step: 0,
        operation: `Searching for target ${target}`,
        highlights: [],
        focus: null,
        state: { values, target, checkedIndex: null, foundIndex: null, completed: false },
        snapshotId: "snap-0",
      },
    ];
    let foundIndex: number | null = null;
    let step = 0;
    for (let i = 0; i < values.length; i += 1) {
      step += 1;
      if (values[i] === target) {
        foundIndex = i;
        frames.push({
          step,
          operation: `Found target ${target} at index ${i}`,
          highlights: [String(i)],
          focus: String(i),
          state: { values, target, checkedIndex: i, foundIndex: i, completed: true },
          snapshotId: `snap-${step}`,
        });
        break;
      }
      frames.push({
        step,
        operation: `Comparing index ${i} (${values[i]}) with target ${target}`,
        highlights: [String(i)],
        focus: String(i),
        state: { values, target, checkedIndex: i, foundIndex: null, completed: false },
        snapshotId: `snap-${step}`,
      });
    }
    if (foundIndex === null) {
      step += 1;
      frames.push({
        step,
        operation: `Target ${target} is not present in the array`,
        highlights: [],
        focus: null,
        state: { values, target, checkedIndex: values.length - 1, foundIndex: null, completed: true },
        snapshotId: `snap-${step}`,
      });
    }
    return frames;
  },
  viewType: "array",
};
