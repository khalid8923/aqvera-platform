import { test, assert, assertEquals } from "./harness.ts";
import { bfsSim } from "../algorithms/bfs.ts";
import { dfsSim } from "../algorithms/dfs.ts";
import { dijkstraSim } from "../algorithms/dijkstra.ts";
import { recursionTraceSim } from "../algorithms/recursion-trace.ts";

test("BFS visit order", () => {
  const frames = bfsSim.generateFrames({ adjacency: { A: ["B", "C"], B: ["D", "E"], C: ["F"], D: ["G"], E: [], F: [], G: [] }, start: "A" });
  const last = frames[frames.length - 1].state as { order: string[]; completed: boolean };
  assert(last.completed);
  // BFS from A: A, then B, C, then D, E, F, then G
  assertEquals(last.order, ["A", "B", "C", "D", "E", "F", "G"]);
});

test("BFS invalid start errors", () => {
  const result = bfsSim.parseInput("A:B\nStart: Z");
  assert(result.error !== null);
});

test("DFS visit order", () => {
  const frames = dfsSim.generateFrames({ adjacency: { A: ["B", "C"], B: ["D", "E"], C: ["F"], D: ["G"], E: [], F: [], G: [] }, start: "A" });
  const last = frames[frames.length - 1].state as { order: string[]; completed: boolean };
  assert(last.completed);
  // DFS pushes reversed neighbors: A -> B -> D -> G, then E, then C -> F
  assertEquals(last.order, ["A", "B", "D", "G", "E", "C", "F"]);
});

test("Dijkstra shortest distances", () => {
  const frames = dijkstraSim.generateFrames({
    edges: [
      { source: "A", target: "B", weight: 4 },
      { source: "A", target: "C", weight: 2 },
      { source: "C", target: "B", weight: 1 },
      { source: "B", target: "D", weight: 5 },
      { source: "C", target: "D", weight: 8 },
      { source: "D", target: "E", weight: 2 },
    ],
    nodes: ["A", "B", "C", "D", "E"],
    source: "A",
  });
  const last = frames[frames.length - 1].state as { distances: Record<string, number>; completed: boolean };
  assert(last.completed);
  // A=0, C=2, B=min(4, 2+1=3)=3, D=min(3+5=8, 2+8=10)=8, E=8+2=10
  assertEquals(last.distances["A"], 0);
  assertEquals(last.distances["C"], 2);
  assertEquals(last.distances["B"], 3);
  assertEquals(last.distances["D"], 8);
  assertEquals(last.distances["E"], 10);
});

test("Dijkstra rejects negative weight", () => {
  const result = dijkstraSim.parseInput("A-B:-1\nSource: A");
  assert(result.error !== null);
});

test("recursion trace factorial", () => {
  const frames = recursionTraceSim.generateFrames({ kind: "factorial", n: 4 });
  const last = frames[frames.length - 1].state as { result: number | null; calls: number; maxDepth: number };
  assert(last.completed);
  assertEquals(last.result, 24);
  assertEquals(last.calls, 4);
});

test("recursion trace fibonacci", () => {
  const frames = recursionTraceSim.generateFrames({ kind: "fibonacci", n: 6 });
  const last = frames[frames.length - 1].state as { result: number | null; calls: number };
  assert(last.completed);
  assertEquals(last.result, 8);
});

test("recursion trace invalid n errors", () => {
  const result = recursionTraceSim.parseInput("function:factorial; n:25");
  assert(result.error !== null);
});
