import type { SimCategory, SimDefinition } from "./types.ts";
import { arraySim } from "./data-structures/arrays.ts";
import { stackSim } from "./data-structures/stacks.ts";
import { queueSim } from "./data-structures/queues.ts";
import { linkedListSim } from "./data-structures/linked-lists.ts";
import { binaryTreeSim } from "./data-structures/binary-trees.ts";
import { binarySearchTreeSim } from "./data-structures/binary-search-trees.ts";
import { graphSim } from "./data-structures/graphs.ts";
import { linearSearchSim } from "./algorithms/linear-search.ts";
import { binarySearchSim } from "./algorithms/binary-search.ts";
import { bubbleSortSim } from "./algorithms/bubble-sort.ts";
import { selectionSortSim } from "./algorithms/selection-sort.ts";
import { insertionSortSim } from "./algorithms/insertion-sort.ts";
import { mergeSortSim } from "./algorithms/merge-sort.ts";
import { quickSortSim } from "./algorithms/quick-sort.ts";
import { bfsSim } from "./algorithms/bfs.ts";
import { dfsSim } from "./algorithms/dfs.ts";
import { dijkstraSim } from "./algorithms/dijkstra.ts";
import { recursionTraceSim } from "./algorithms/recursion-trace.ts";

const definitions: SimDefinition[] = [
  arraySim,
  stackSim,
  queueSim,
  linkedListSim,
  binaryTreeSim,
  binarySearchTreeSim,
  graphSim,
  linearSearchSim,
  binarySearchSim,
  bubbleSortSim,
  selectionSortSim,
  insertionSortSim,
  mergeSortSim,
  quickSortSim,
  bfsSim,
  dfsSim,
  dijkstraSim,
  recursionTraceSim,
];

export const simulationRegistry = {
  all(): SimDefinition[] {
    return [...definitions];
  },
  get(key: string): SimDefinition | undefined {
    return definitions.find((def) => def.key === key);
  },
  register(def: SimDefinition): void {
    if (definitions.some((existing) => existing.key === def.key)) {
      return;
    }
    definitions.push(def);
  },
  categories(): SimCategory[] {
    return Array.from(new Set(definitions.map((def) => def.category)));
  },
};
