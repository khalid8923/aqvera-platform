export interface TreeNodePosition {
  id: string | number;
  x: number;
  y: number;
}

export interface TreeEdge {
  from: string | number;
  to: string | number;
}

/**
 * Lays out a complete binary tree stored in level-order array form.
 * Node i has children 2i+1 (left) and 2i+2 (right).
 */
export function binaryTreeLayout(values: unknown[]): { positions: Map<number, TreeNodePosition>; edges: TreeEdge[] } {
  const positions = new Map<number, TreeNodePosition>();
  const edges: TreeEdge[] = [];
  const n = values.length;
  if (n === 0) return { positions, edges };

  const place = (index: number, x: number, y: number, dx: number): void => {
    positions.set(index, { id: index, x, y });
    const left = 2 * index + 1;
    const right = 2 * index + 2;
    if (left < n) {
      edges.push({ from: index, to: left });
      place(left, x - dx, y + 64, dx * 0.55);
    }
    if (right < n) {
      edges.push({ from: index, to: right });
      place(right, x + dx, y + 64, dx * 0.55);
    }
  };

  place(0, 300, 40, 150);
  return { positions, edges };
}

export interface BSTNode {
  value: number;
  left: BSTNode | null;
  right: BSTNode | null;
}

/**
 * Lays out a BST using inorder x-position and depth y-position.
 */
export function bstLayout(root: BSTNode | null): { positions: Map<string, TreeNodePosition>; edges: TreeEdge[] } {
  const positions = new Map<string, TreeNodePosition>();
  const edges: TreeEdge[] = [];
  let xCursor = 0;

  const idMap = new WeakMap<object, string>();
  let counter = 0;
  const getId = (node: BSTNode) => {
    let id = idMap.get(node);
    if (!id) {
      id = `n${counter++}`;
      idMap.set(node, id);
    }
    return id;
  };

  const build = (node: BSTNode | null, depth: number): void => {
    if (node === null) return;
    build(node.left, depth + 1);
    const id = getId(node);
    positions.set(id, { id, x: 80 + xCursor * 110, y: 50 + depth * 70 });
    xCursor += 1;
    if (node.left) edges.push({ from: id, to: getId(node.left) });
    if (node.right) edges.push({ from: id, to: getId(node.right) });
    build(node.right, depth + 1);
  };

  build(root, 0);
  return { positions, edges };
}
