import type { SimDefinition, SimFrame } from "../types.ts";

export interface BSTNode {
  value: number;
  left: BSTNode | null;
  right: BSTNode | null;
}

type BSTState = { root: BSTNode | null; lastValue: number | null };

const cloneNode = (node: BSTNode | null): BSTNode | null =>
  node === null ? null : { value: node.value, left: cloneNode(node.left), right: cloneNode(node.right) };

const insertNode = (node: BSTNode | null, value: number): BSTNode => {
  if (node === null) return { value, left: null, right: null };
  if (value < node.value) {
    return { ...node, left: insertNode(node.left, value) };
  }
  return { ...node, right: insertNode(node.right, value) };
};

const findMin = (node: BSTNode): BSTNode => {
  let current = node;
  while (current.left !== null) current = current.left;
  return current;
};

const deleteNode = (node: BSTNode | null, value: number): BSTNode | null => {
  if (node === null) return null;
  if (value < node.value) {
    return { ...node, left: deleteNode(node.left, value) };
  }
  if (value > node.value) {
    return { ...node, right: deleteNode(node.right, value) };
  }
  // value === node.value
  if (node.left === null) return node.right;
  if (node.right === null) return node.left;
  const successor = findMin(node.right);
  return {
    value: successor.value,
    left: node.left,
    right: deleteNode(node.right, successor.value),
  };
};

const treeContains = (node: BSTNode | null, value: number): boolean => {
  if (node === null) return false;
  if (node.value === value) return true;
  return value < node.value ? treeContains(node.left, value) : treeContains(node.right, value);
};

const parseBSTOps = (raw: string | null): Array<{ op: string; value: number }> => {
  if (!raw) return [];
  return raw
    .split(/[,\n;]+/)
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const [op, valueRaw] = part.split(":").map((s) => s.trim());
      const value = Number(valueRaw);
      if (!op || Number.isNaN(value)) {
        throw new Error(`Invalid BST operation: ${part}. Use INSERT:n or DELETE:n.`);
      }
      return { op: op.toLowerCase(), value };
    })
    .filter((item) => item.op === "insert" || item.op === "delete");
};

export const binarySearchTreeSim: SimDefinition<BSTState> = {
  key: "sim-binary-search-tree",
  label: "Binary Search Tree",
  category: "data-structure",
  complexity: { time: "O(h)", space: "O(h)" },
  description:
    "Binary search tree: left child smaller, right child larger. Insert maintains the BST order. Delete handles zero-, one-, and two-child nodes using the inorder successor.",
  placeholder: "INSERT:5, INSERT:3, INSERT:7, INSERT:2, INSERT:4, DELETE:3",
  parseInput(raw: string) {
    if (!raw.trim()) {
      return { input: { root: null, lastValue: null }, error: null };
    }
    const semicolon = raw.indexOf(";");
    const valuesRaw = semicolon === -1 ? raw : raw.slice(0, semicolon);
    const operationsRaw = semicolon === -1 ? null : raw.slice(semicolon + 1);
    const values = valuesRaw
      .split(/[,\s]+/)
      .map((t) => t.trim())
      .filter(Boolean)
      .map(Number)
      .filter((n) => !Number.isNaN(n));
    if (valuesRaw.trim() !== "" && values.length === 0) {
      return { input: null, error: "Provide comma-separated numeric values (e.g. 5, 3, 7, 2, 4)." };
    }
    try {
      const operations = parseBSTOps(operationsRaw);
      return { input: { values, operations, root: null, lastValue: null }, error: null };
    } catch (error) {
      return { input: null, error: (error as Error).message };
    }
  },
  initialState(input: unknown): BSTState {
    return { root: null, lastValue: null };
  },
  generateFrames(input: unknown): SimFrame<BSTState>[] {
    const typed = input as {
      values: number[];
      operations: Array<{ op: string; value: number }>;
    } | null;
    const values = [...(typed?.values ?? [])];
    const operations = [...(typed?.operations ?? [])];
    const frames: SimFrame<BSTState>[] = [
      {
        step: 0,
        operation: "Empty binary search tree",
        highlights: [],
        focus: null,
        state: { root: null, lastValue: null },
        snapshotId: "snap-0",
      },
    ];
    let root: BSTNode | null = null;
    let step = 0;
    // Seed initial values as inserts so the tree build is visible step by step.
    const allOps = values.map((v) => ({ op: "insert" as const, value: v } as const)).concat(operations);
    for (const item of allOps) {
      step += 1;
      let highlight: string | null = null;
      let operation = "";
      try {
        if (item.op === "insert") {
          root = insertNode(root, item.value);
          highlight = String(item.value);
          operation = `insert ${item.value}`;
        } else if (item.op === "delete") {
          if (!treeContains(root, item.value)) {
            throw new Error(`Value ${item.value} is not in the tree.`);
          }
          root = deleteNode(root, item.value);
          highlight = String(item.value);
          operation = `delete ${item.value}`;
        }
      } catch (error) {
        frames.push({
          step,
          operation: `Error: ${(error as Error).message}`,
          highlights: [],
          focus: null,
          state: { root: cloneNode(root), lastValue: null },
          snapshotId: `snap-${step}`,
        });
        continue;
      }
      frames.push({
        step,
        operation,
        highlights: highlight === null ? [] : [highlight],
        focus: highlight,
        state: { root: cloneNode(root), lastValue: item.value },
        snapshotId: `snap-${step}`,
      });
    }
    return frames;
  },
  viewType: "binary-search-tree",
};
