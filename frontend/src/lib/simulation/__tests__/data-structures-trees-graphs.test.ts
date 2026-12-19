import { test, assert, assertEquals } from "./harness.ts";
import { linkedListSim } from "../data-structures/linked-lists.ts";
import { binaryTreeSim } from "../data-structures/binary-trees.ts";
import { binarySearchTreeSim } from "../data-structures/binary-search-trees.ts";
import { graphSim } from "../data-structures/graphs.ts";

test("linked list insert/delete/reverse/append/prepend", () => {
  const frames = linkedListSim.generateFrames({
    values: [1, 2, 3],
    operations: [
      { op: "insert", args: ["1", "9"] },
      { op: "delete", args: ["2"] },
      { op: "reverse", args: [] },
      { op: "append", args: ["5"] },
      { op: "prepend", args: ["0"] },
    ],
  });
  assertEquals(frames[0].state, { nodes: [1, 2, 3] });
  const last = frames[frames.length - 1].state as { nodes: number[] };
  // [1,2,3] -> insert 9 at 1 -> [1,9,2,3] -> delete 2 -> [1,9,3] -> reverse -> [3,9,1] -> append 5 -> [3,9,1,5] -> prepend 0 -> [0,3,9,1,5]
  assertEquals(last.nodes, [0, 3, 9, 1, 5]);
});

test("linked list delete out of range errors", () => {
  const frames = linkedListSim.generateFrames({
    values: [1],
    operations: [{ op: "delete", args: ["5"] }],
  });
  const last = frames[frames.length - 1];
  assert(last.operation.startsWith("Error:"), "out of range delete should error");
});

test("binary tree level order insert", () => {
  const frames = binaryTreeSim.generateFrames({
    values: [],
    operations: [
      { op: "insert", value: 5 },
      { op: "insert", value: 3 },
      { op: "insert", value: 7 },
      { op: "insert", value: 2 },
    ],
  });
  // level-order array: [5,3,7,2]
  const last = frames[frames.length - 1].state as { values: number[] };
  assertEquals(last.values, [5, 3, 7, 2]);
});

test("binary tree delete value", () => {
  const frames = binaryTreeSim.generateFrames({
    values: [5, 3, 7],
    operations: [{ op: "delete", value: 3 }],
  });
  const last = frames[frames.length - 1].state as { values: number[] };
  assertEquals(last.values, [5, 7]);
});

test("binary tree delete missing errors", () => {
  const frames = binaryTreeSim.generateFrames({
    values: [1, 2],
    operations: [{ op: "delete", value: 99 }],
  });
  const last = frames[frames.length - 1];
  assert(last.operation.startsWith("Error:"), "delete missing should error");
});

test("BST insert maintains order structure", () => {
  const frames = binarySearchTreeSim.generateFrames({
    values: [],
    operations: [
      { op: "insert", value: 5 },
      { op: "insert", value: 3 },
      { op: "insert", value: 7 },
      { op: "insert", value: 2 },
      { op: "insert", value: 4 },
    ],
  });
  const last = frames[frames.length - 1].state as { root: { value: number; left: unknown; right: unknown } | null };
  assert(last.root !== null);
  assertEquals(last.root.value, 5);
  assertEquals(last.root.left!.value, 3);
  assertEquals(last.root.right!.value, 7);
});

test("BST delete two-child node uses successor", () => {
  const frames = binarySearchTreeSim.generateFrames({
    values: [],
    operations: [
      { op: "insert", value: 5 },
      { op: "insert", value: 3 },
      { op: "insert", value: 7 },
      { op: "insert", value: 6 },
      { op: "insert", value: 8 },
      { op: "delete", value: 7 },
    ],
  });
  const last = frames[frames.length - 1].state as { root: { value: number; left: unknown; right: unknown } | null };
  assert(last.root !== null);
  // 7 replaced by inorder successor 8 (min of right subtree {8})
  assertEquals(last.root.right!.value, 8);
});

test("graph add nodes and edges", () => {
  const frames = graphSim.generateFrames({
    nodes: [],
    edges: [],
    operations: [
      { op: "add-node", target: "A" },
      { op: "add-node", target: "B" },
      { op: "add-node", target: "C" },
      { op: "add-edge", target: "A-B" },
      { op: "add-edge", target: "B-C" },
    ],
  });
  const last = frames[frames.length - 1].state as { nodes: string[]; edges: Array<{ source: string; target: string }> };
  assertEquals(last.nodes, ["A", "B", "C"]);
  assertEquals(last.edges.length, 2);
});

test("graph duplicate node errors", () => {
  const frames = graphSim.generateFrames({
    nodes: [],
    edges: [],
    operations: [
      { op: "add-node", target: "A" },
      { op: "add-node", target: "A" },
    ],
  });
  const last = frames[frames.length - 1];
  assert(last.operation.startsWith("Error:"), "duplicate node should error");
});

test("graph remove edge that does not exist errors", () => {
  const frames = graphSim.generateFrames({
    nodes: [],
    edges: [],
    operations: [
      { op: "add-node", target: "A" },
      { op: "add-node", target: "B" },
      { op: "remove-edge", target: "A-B" },
    ],
  });
  const last = frames[frames.length - 1];
  assert(last.operation.startsWith("Error:"), "remove missing edge should error");
});
