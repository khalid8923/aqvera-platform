import type { SimDefinition, SimFrame } from "../types.ts";

interface WeightedEdge { source: string; target: string; weight: number }
type DijkstraState = {
  source: string;
  nodes: string[];
  distances: Record<string, number>;
  previous: Record<string, string | null>;
  settled: string[];
  current: string | null;
  completed: boolean;
};

const parseEdges = (raw: string): { edges: WeightedEdge[]; error: string | null } => {
  const edges: WeightedEdge[] = [];
  for (const part of raw.split(/[,\n;]+/)) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const match = trimmed.match(/^([^\s:-]+)\s*-\s*([^\s:-]+)\s*:\s*(-?[\d.]+)$/);
    if (!match) {
      return { edges: [], error: `Invalid edge '${trimmed}'. Use A-B:weight.` };
    }
    const [, left, right, weightText] = match;
    const weight = Number(weightText);
    if (weight < 0) return { edges: [], error: "Dijkstra requires non-negative edge weights." };
    edges.push({ source: left, target: right, weight });
  }
  if (edges.length === 0) return { edges: [], error: "Provide at least one weighted edge (e.g. A-B:4, A-C:2)." };
  return { edges, error: null };
};

export const dijkstraSim: SimDefinition<DijkstraState> = {
  key: "sim-dijkstra",
  label: "Dijkstra's Shortest Path",
  category: "algorithm",
  complexity: { time: "O((V + E) log V)", space: "O(V)" },
  description:
    "Finds the shortest distance from a source node to every reachable node in a weighted graph with non-negative edges. Settles the closest unsettled node each step.",
  placeholder: "A-B:4, A-C:2, C-B:1, B-D:5, C-D:8, D-E:2\nSource: A",
  parseInput(raw: string) {
    const lines = raw.split("\n");
    const edgesRaw = lines[0];
    let sourceRaw = "";
    for (const line of lines.slice(1)) {
      if (line.toLowerCase().startsWith("source:")) sourceRaw = line.slice("source:".length).trim();
    }
    const parsed = parseEdges(edgesRaw);
    if (parsed.error) return { input: null, error: parsed.error };
    const edges = parsed.edges;
    const nodes = Array.from(new Set(edges.flatMap((e) => [e.source, e.target])));
    const source = sourceRaw || nodes[0];
    if (!nodes.includes(source)) {
      return { input: null, error: `Source '${source}' is not in the graph.` };
    }
    return { input: { edges, nodes, source }, error: null };
  },
  initialState(input: unknown): DijkstraState {
    return { source: "", nodes: [], distances: {}, previous: {}, settled: [], current: null, completed: false };
  },
  generateFrames(input: unknown): SimFrame<DijkstraState>[] {
    const typed = input as { edges: WeightedEdge[]; nodes: string[]; source: string } | null;
    const edges = typed ? typed.edges : [];
    const nodes = typed ? typed.nodes : [];
    const source = typed ? typed.source : "";
    const frames: SimFrame<DijkstraState>[] = [
      {
        step: 0,
        operation: `Dijkstra from source ${source}`,
        highlights: [],
        focus: null,
        state: { source, nodes, distances: {}, previous: {}, settled: [], current: null, completed: false },
        snapshotId: "snap-0",
      },
    ];
    const adjacency: Record<string, Array<{ target: string; weight: number }>> = {};
    for (const node of nodes) adjacency[node] = [];
    for (const { source: s, target, weight } of edges) {
      adjacency[s].push({ target, weight });
      adjacency[target].push({ target: s, weight });
    }
    const distances: Record<string, number> = {};
    const previous: Record<string, string | null> = {};
    for (const node of nodes) {
      distances[node] = Infinity;
      previous[node] = null;
    }
    distances[source] = 0;
    const unsettled = new Set(nodes);
    const settled: string[] = [];
    let step = 0;
    while (unsettled.size > 0) {
      // Pick unsettled node with smallest distance.
      let current: string | null = null;
      let best = Infinity;
      for (const node of unsettled) {
        if (distances[node] < best) {
          best = distances[node];
          current = node;
        }
      }
      if (current === null || best === Infinity) break;
      unsettled.delete(current);
      settled.push(current);
      step += 1;
      for (const { target, weight } of adjacency[current] || []) {
        if (!unsettled.has(target)) continue;
        const candidate = distances[current] + weight;
        if (candidate < distances[target]) {
          distances[target] = candidate;
          previous[target] = current;
        }
      }
      frames.push({
        step,
        operation: `Settle ${current} (distance ${formatDistance(distances[current])})`,
        highlights: [current],
        focus: current,
        state: {
          source,
          nodes,
          distances: { ...distances },
          previous: { ...previous },
          settled: [...settled],
          current,
          completed: false,
        },
        snapshotId: `snap-${step}`,
      });
    }
    step += 1;
    const unreachable = nodes.filter((n) => distances[n] === Infinity && n !== source);
    frames.push({
      step,
      operation: `Dijkstra complete. Shortest distances from ${source}: ${formatDistances(distances)}`,
      highlights: [],
      focus: null,
      state: {
        source,
        nodes,
        distances: { ...distances },
        previous: { ...previous },
        settled: [...settled],
        current: null,
        completed: true,
      },
      snapshotId: `snap-${step}`,
    });
    return frames;
  },
  viewType: "graph",
};

const formatDistance = (d: number): string => (d === Infinity ? "∞" : String(d));
const formatDistances = (distances: Record<string, number>): string =>
  Object.entries(distances)
    .map(([node, d]) => `${node}=${formatDistance(d)}`)
    .join(", ");
