import type { SimDefinition, SimFrame } from "../types.ts";

interface GraphEdge { source: string; target: string }
type GraphState = { nodes: string[]; edges: GraphEdge[] };

const parseGraphOps = (raw: string | null): Array<{ op: string; target: string }> => {
  if (!raw) return [];
  return raw
    .split(/[,\n;]+/)
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const [op, ...rest] = part.split(":").map((s) => s.trim());
      const target = rest.join(":");
      if (!op || !target) {
        throw new Error(`Invalid graph operation: ${part}. Use ADD-NODE:A or ADD-EDGE:A-B.`);
      }
      return { op: op.toLowerCase(), target };
    })
    .filter((item) => item.op === "add-node" || item.op === "remove-node" || item.op === "add-edge" || item.op === "remove-edge");
};

const edgeKey = (e: GraphEdge) => `${e.source}|${e.target}`;

export const graphSim: SimDefinition<GraphState> = {
  key: "sim-graph",
  label: "Graph",
  category: "data-structure",
  complexity: { time: "O(V + E)", space: "O(V + E)" },
  description:
    "Undirected graph. Add or remove nodes and edges. Use ADD-NODE:name, REMOVE-NODE:name, ADD-EDGE:A-B, REMOVE-EDGE:A-B.",
  placeholder: "ADD-NODE:A, ADD-NODE:B, ADD-NODE:C, ADD-EDGE:A-B, ADD-EDGE:B-C",
  parseInput(raw: string) {
    if (!raw.trim()) {
      return { input: { nodes: [], edges: [] }, error: null };
    }
    try {
      const operations = parseGraphOps(raw);
      return { input: { nodes: [], edges: [], operations }, error: null };
    } catch (error) {
      return { input: null, error: (error as Error).message };
    }
  },
  initialState(input: unknown): GraphState {
    return { nodes: [], edges: [] };
  },
  generateFrames(input: unknown): SimFrame<GraphState>[] {
    const typed = input as { nodes: string[]; edges: GraphEdge[]; operations: Array<{ op: string; target: string }> } | null;
    const operations = typed ? typed.operations : [];
    const frames: SimFrame<GraphState>[] = [
      {
        step: 0,
        operation: "Empty graph",
        highlights: [],
        focus: null,
        state: { nodes: [], edges: [] },
        snapshotId: "snap-0",
      },
    ];
    let nodes: string[] = [];
    let edges: GraphEdge[] = [];
    let step = 0;
    for (const item of operations) {
      step += 1;
      let highlight: string | null = null;
      let operation = "";
      try {
        if (item.op === "add-node") {
          if (nodes.includes(item.target)) throw new Error(`Node ${item.target} already exists.`);
          nodes.push(item.target);
          highlight = item.target;
          operation = `add node ${item.target}`;
        } else if (item.op === "remove-node") {
          if (!nodes.includes(item.target)) throw new Error(`Node ${item.target} does not exist.`);
          nodes = nodes.filter((n) => n !== item.target);
          edges = edges.filter((e) => e.source !== item.target && e.target !== item.target);
          highlight = item.target;
          operation = `remove node ${item.target}`;
        } else if (item.op === "add-edge") {
          const [source, target] = item.target.split("-").map((s) => s.trim());
          if (!source || !target) throw new Error(`Edge must look like A-B: ${item.target}`);
          if (!nodes.includes(source) || !nodes.includes(target)) {
            throw new Error(`Both nodes must exist before adding edge ${source}-${target}.`);
          }
          if (edges.some((e) => edgeKey(e) === edgeKey({ source, target }) || edgeKey(e) === edgeKey({ source: target, target: source }))) {
            throw new Error(`Edge ${source}-${target} already exists.`);
          }
          edges.push({ source, target });
          highlight = `${source}-${target}`;
          operation = `add edge ${source}-${target}`;
        } else if (item.op === "remove-edge") {
          const [source, target] = item.target.split("-").map((s) => s.trim());
          const before = edges.length;
          edges = edges.filter(
            (e) => !(e.source === source && e.target === target) && !(e.source === target && e.target === source),
          );
          if (edges.length === before) throw new Error(`Edge ${source}-${target} does not exist.`);
          highlight = `${source}-${target}`;
          operation = `remove edge ${source}-${target}`;
        }
      } catch (error) {
        frames.push({
          step,
          operation: `Error: ${(error as Error).message}`,
          highlights: [],
          focus: null,
          state: { nodes: [...nodes], edges: [...edges] },
          snapshotId: `snap-${step}`,
        });
        continue;
      }
      frames.push({
        step,
        operation,
        highlights: highlight === null ? [] : [highlight],
        focus: highlight,
        state: { nodes: [...nodes], edges: [...edges] },
        snapshotId: `snap-${step}`,
      });
    }
    return frames;
  },
  viewType: "graph",
};
