import { test, assert, assertEquals } from "./harness.ts";
import { simulationRegistry } from "../registry.ts";

test("registry contains all 18 simulations", () => {
  const all = simulationRegistry.all();
  assertEquals(all.length, 18);
});

test("registry keys are unique", () => {
  const all = simulationRegistry.all();
  const keys = all.map((s) => s.key);
  assertEquals(new Set(keys).size, keys.length);
});

test("expected simulations registered", () => {
  const expected = [
    "sim-array",
    "sim-stack",
    "sim-queue",
    "sim-linked-list",
    "sim-binary-tree",
    "sim-binary-search-tree",
    "sim-graph",
    "sim-linear-search",
    "sim-binary-search",
    "sim-bubble-sort",
    "sim-selection-sort",
    "sim-insertion-sort",
    "sim-merge-sort",
    "sim-quick-sort",
    "sim-bfs",
    "sim-dfs",
    "sim-dijkstra",
    "sim-recursion-trace",
  ];
  for (const key of expected) {
    assert(simulationRegistry.get(key) !== undefined, `missing ${key}`);
  }
});

test("registry covers both categories", () => {
  const all = simulationRegistry.all();
  const categories = new Set(all.map((s) => s.category));
  assert(categories.has("data-structure"));
  assert(categories.has("algorithm"));
});

test("each simulation has valid complexity and can generate frames", () => {
  const minimalInput: Record<string, string> = {
    "sim-array": "1, 2, 3",
    "sim-stack": "PUSH:1",
    "sim-queue": "ENQUEUE:1",
    "sim-linked-list": "1, 2, 3",
    "sim-binary-tree": "",
    "sim-binary-search-tree": "",
    "sim-graph": "ADD-NODE:A",
    "sim-linear-search": "1, 2; 2",
    "sim-binary-search": "1, 2; 2",
    "sim-bubble-sort": "3, 1, 2",
    "sim-selection-sort": "3, 1, 2",
    "sim-insertion-sort": "3, 1, 2",
    "sim-merge-sort": "3, 1, 2",
    "sim-quick-sort": "3, 1, 2",
    "sim-bfs": "A:B\nStart: A",
    "sim-dfs": "A:B\nStart: A",
    "sim-dijkstra": "A-B:1\nSource: A",
    "sim-recursion-trace": "function:factorial; n:3",
  };
  for (const sim of simulationRegistry.all()) {
    assert(sim.complexity.time.length > 0);
    assert(sim.complexity.space.length > 0);
    assert(sim.label.length > 0);
    assert(sim.description.length > 0);
    assert(sim.placeholder.length > 0);
    const raw = minimalInput[sim.key];
    assert(raw !== undefined, `no minimal input for ${sim.key}`);
    const parsed = sim.parseInput(raw);
    assert(parsed.error === null, `parse failed for ${sim.key}: ${parsed.error}`);
    assert(parsed.input !== null);
    const frames = sim.generateFrames(parsed.input);
    assert(frames.length >= 1);
    assertEquals(frames[0].step, 0);
  }
});
