// Simulation engine types for AQVERA interactive programming simulations.
// Pure TypeScript (no React) so the core logic is independently testable.

export type SimCategory = "data-structure" | "algorithm";
export type SimStatus = "idle" | "running" | "paused" | "completed";
export type SimViewType =
  | "array"
  | "stack"
  | "queue"
  | "linked-list"
  | "binary-tree"
  | "binary-search-tree"
  | "graph";

export interface SimFrame<TState = unknown> {
  step: number;
  operation: string;
  highlights: string[];
  focus: string | null;
  state: TState;
  snapshotId: string;
}

export interface SimParseResult {
  input: unknown;
  error: string | null;
}

export interface SimDefinition<TState = unknown> {
  key: string;
  label: string;
  category: SimCategory;
  complexity: { time: string; space: string };
  description: string;
  placeholder: string;
  parseInput(raw: string): SimParseResult;
  initialState(input: unknown): TState;
  generateFrames(input: unknown): SimFrame<TState>[];
  viewType: SimViewType;
}

export interface EngineState<TState = unknown> {
  status: SimStatus;
  currentStep: number;
  totalSteps: number;
  frame: SimFrame<TState> | null;
  speed: number;
  input: string;
  isAtStart: boolean;
  isAtEnd: boolean;
  definitionKey: string;
}

export interface Engine<TState = unknown> {
  readonly definition: SimDefinition<TState>;
  load(rawInput: string): { ok: boolean; error: string | null; totalSteps: number };
  play(): void;
  pause(): void;
  stepForward(): boolean;
  stepBackward(): boolean;
  reset(): void;
  setSpeed(ms: number): void;
  goToStep(step: number): void;
  getState(): EngineState<TState>;
  subscribe(listener: (state: EngineState<TState>) => void): () => void;
  destroy(): void;
}

export const DEFAULT_SPEED_MS = 700;
export const MIN_SPEED_MS = 100;
export const MAX_SPEED_MS = 2000;
