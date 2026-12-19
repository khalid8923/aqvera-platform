import type { SimDefinition, SimFrame } from "../types.ts";

type GraphTraversalState = {
  adjacency: Record<string, string[]>;
  start: string;
  order: string[];
  visited: string[];
  queue: string[];
  current: string | null;
  completed: boolean;
};

const parseAdjacency = (raw: string): { adjacency: Record<string, string[]>; error: string | null } => {
  const adjacency: Record<string, string[]> = {};
  for (const entry of raw.split(/[;\n]+/)) {
    const trimmed = entry.trim();
    if (!trimmed) continue;
    if (!trimmed.includes(":")) {
      return { adjacency: {}, error: "Adjacency entries must look like A:B,C." };
    }
    const [node, neighborsRaw] = trimmed.split(":", 2).map((s) => s.trim());
    if (!node) {
      return { adjacency: {}, error: "Each entry needs a node name before the colon." };
    }
    adjacency[node] = adjacency[node] || [];
    for (const neighbor of neighborsRaw.split(",")) {
      const neighborName = neighbor.trim();
      if (neighborName) {
        adjacency[node].push(neighborName);
        adjacency[neighborName] = adjacency[neighborName] || [];
      }
    }
  }
  if (Object.keys(adjacency).length === 0) {
    return { adjacency: {}, error: "Provide an adjacency list (e.g. A:B,C; B:D,E)." };
  }
  return { adjacency, error: null };
};

export const bfsSim: SimDefinition<GraphTraversalState> = {
  key: "sim-bfs",
  label: "Breadth-First Search (BFS)",
  category: "algorithm",
  complexity: { time: "O(V + E)", space: "O(V)" },
  description:
    "Explores the graph level by level using a queue. Visits the start node, then its neighbors, then their neighbors, in discovery order.",
  placeholder: "A:B,C; B:D,E; C:F; D:G\nStart: A",
  parseInput(raw: string) {
    const lines = raw.split("\n");
    const adjacencyRaw = lines[0];
    let startRaw = "";
    for (const line of lines.slice(1)) {
      if (line.toLowerCase().startsWith("start:")) startRaw = line.slice("start:".length).trim();
    }
    const parsed = parseAdjacency(adjacencyRaw);
    if (parsed.error) return { input: null, error: parsed.error };
    const adjacency = parsed.adjacency;
    const start = startRaw || Object.keys(adjacency)[0];
    if (!(start in adjacency)) {
      return { input: null, error: `Start node '${start}' is not in the graph.` };
    }
    return { input: { adjacency, start }, error: null };
  },
  initialState(input: unknown): GraphTraversalState {
    const typed = input as { adjacency: Record<string, string[]>; start: string } | null;
    return {
      adjacency: typed ? typed.adjacency : {},
      start: typed ? typed.start : "",
      order: [],
      visited: [],
      queue: [],
      current: null,
      completed: false,
    };
  },
  generateFrames(input: unknown): SimFrame<GraphTraversalState>[] {
    const typed = input as { adjacency: Record<string, string[]>; start: string } | null;
    const adjacency = typed ? typed.adjacency : {};
    const start = typed ? typed.start : "";
    const frames: SimFrame<GraphTraversalState>[] = [
      {
        step: 0,
        operation: `BFS starting at ${start}`,
        highlights: [],
        focus: null,
        state: { adjacency, start, order: [], visited: [], queue: [start], current: null, completed: false },
        snapshotId: "snap-0",
      },
    ];
    const order: string[] = [];
    const visited: string[] = [];
    const seen = new Set([start]);
    const queue: string[] = [start];
    let step = 0;
    while (queue.length > 0) {
      const current = queue.shift()!;
      step += 1;
      if (!visited.includes(current)) visited.push(current);
      order.push(current);
      const neighbors = adjacency[current] || [];
      const enqueued: string[] = [];
      for (const neighbor of neighbors) {
        if (!seen.has(neighbor)) {
          seen.add(neighbor);
          queue.push(neighbor);
          enqueued.push(neighbor);
        }
      }
      frames.push({
        step,
        operation: `Visit ${current}${enqueued.length > 0 ? `; enqueue ${enqueued.join(", ")}` : ""}`,
        highlights: [current],
        focus: current,
        state: { adjacency, start, order: [...order], visited: [...visited], queue: [...queue], current, completed: false },
        snapshotId: `snap-${step}`,
      });
    }
    step += 1;
    frames.push({
      step,
      operation: `BFS complete. Visit order: ${order.join(" → ")}`,
      highlights: [],
      focus: null,
      state: { adjacency, start, order: [...order], visited: [...visited], queue: [], current: null, completed: true },
      snapshotId: `snap-${step}`,
    });
    return frames;
  },
  viewType: "graph",
};
