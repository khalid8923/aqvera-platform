import { test, assert, assertEquals } from "./harness.ts";
import { linearSearchSim } from "../algorithms/linear-search.ts";
import { binarySearchSim } from "../algorithms/binary-search.ts";
import { bubbleSortSim } from "../algorithms/bubble-sort.ts";
import { selectionSortSim } from "../algorithms/selection-sort.ts";
import { insertionSortSim } from "../algorithms/insertion-sort.ts";
import { mergeSortSim } from "../algorithms/merge-sort.ts";
import { quickSortSim } from "../algorithms/quick-sort.ts";

test("linear search finds target", () => {
  const frames = linearSearchSim.generateFrames({ values: [5, 2, 9, 1], target: 9 });
  const last = frames[frames.length - 1].state as { foundIndex: number | null; completed: boolean };
  assertEquals(last.foundIndex, 2);
  assert(last.completed);
  assert(frames[frames.length - 1].operation.includes("Found"));
});

test("linear search not found", () => {
  const frames = linearSearchSim.generateFrames({ values: [5, 2, 9, 1], target: 42 });
  const last = frames[frames.length - 1].state as { foundIndex: number | null; completed: boolean };
  assertEquals(last.foundIndex, null);
  assert(last.completed);
});

test("binary search finds target", () => {
  const frames = binarySearchSim.generateFrames({ values: [1, 3, 5, 7, 9, 11, 13], target: 9 });
  const last = frames[frames.length - 1].state as { foundIndex: number | null; completed: boolean };
  assertEquals(last.foundIndex, 4);
  assert(last.completed);
});

test("binary search not found", () => {
  const frames = binarySearchSim.generateFrames({ values: [1, 3, 5, 7, 9], target: 4 });
  const last = frames[frames.length - 1].state as { foundIndex: number | null; completed: boolean };
  assertEquals(last.foundIndex, null);
  assert(last.completed);
});

test("binary search sorts unsorted input automatically", () => {
  const frames = binarySearchSim.generateFrames({ values: [9, 1, 5], target: 1 });
  const first = frames[0].state as { values: number[] };
  assertEquals(first.values, [1, 5, 9]);
});

const sortSims = [
  { key: "bubble", sim: bubbleSortSim },
  { key: "selection", sim: selectionSortSim },
  { key: "insertion", sim: insertionSortSim },
  { key: "merge", sim: mergeSortSim },
  { key: "quick", sim: quickSortSim },
] as const;

for (const { key, sim } of sortSims) {
  test(`${key} sort produces sorted output`, () => {
    const frames = sim.generateFrames([3, 1, 4, 1, 5, 9, 2, 6]);
    const last = frames[frames.length - 1].state as { values: number[]; completed: boolean };
    assert(last.completed);
    assertEquals(last.values, [1, 1, 2, 3, 4, 5, 6, 9]);
  });

  test(`${key} sort deterministic replay`, () => {
    const input = [6, 3, 8, 1, 9, 2];
    const frames1 = sim.generateFrames(input);
    const frames2 = sim.generateFrames(input);
    assertEquals(frames1.length, frames2.length);
    for (let i = 0; i < frames1.length; i += 1) {
      assertEquals(frames1[i].operation, frames2[i].operation);
      assertEquals(JSON.stringify(frames1[i].state), JSON.stringify(frames2[i].state));
    }
  });

  test(`${key} sort handles empty input`, () => {
    const frames = sim.generateFrames([]);
    const last = frames[frames.length - 1].state as { values: number[]; completed: boolean };
    assert(last.completed);
    assertEquals(last.values, []);
  });

  test(`${key} sort handles single element`, () => {
    const frames = sim.generateFrames([42]);
    const last = frames[frames.length - 1].state as { values: number[]; completed: boolean };
    assert(last.completed);
    assertEquals(last.values, [42]);
  });

  test(`${key} sort already sorted stays sorted`, () => {
    const frames = sim.generateFrames([1, 2, 3, 4, 5]);
    const last = frames[frames.length - 1].state as { values: number[]; completed: boolean };
    assert(last.completed);
    assertEquals(last.values, [1, 2, 3, 4, 5]);
  });
}

test("sorts reject non-numeric input via engine", () => {
  const frames = bubbleSortSim.generateFrames("not numbers" as unknown as string);
  // parseSortInput returns error object, generateFrames returns single error frame
  const only = frames[0];
  assert(only.operation.startsWith("Error:"), "invalid input should error frame");
});
