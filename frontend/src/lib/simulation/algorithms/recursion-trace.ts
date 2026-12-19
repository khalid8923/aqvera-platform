import type { SimDefinition, SimFrame } from "../types.ts";

type TraceCall = { value: number; level: number };
type RecursionState = {
  kind: "factorial" | "fibonacci";
  n: number;
  calls: number;
  maxDepth: number;
  trace: string[];
  callStack: TraceCall[];
  currentCall: TraceCall | null;
  result: number | null;
  completed: boolean;
};

const parseRecursionInput = (raw: string): { kind: "factorial" | "fibonacci"; n: number } | { error: string } => {
  let kind: "factorial" | "fibonacci" = "fibonacci";
  let n: number | null = null;
  for (const line of raw.split(/[\n;]+/)) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    const [key, ...rest] = trimmed.split(":").map((s) => s.trim());
    if (key === "function") {
      const value = rest.join(":").toLowerCase();
      if (value === "factorial") kind = "factorial";
      else if (value === "fibonacci") kind = "fibonacci";
      else return { error: "Function must be 'factorial' or 'fibonacci'." };
    }
    if (key === "n") n = Number(rest.join(":"));
  }
  if (n === null || Number.isNaN(n) || n < 0 || n > 20) {
    return { error: "Provide n as an integer between 0 and 20 (e.g. function:factorial; n:6)." };
  }
  return { kind, n };
};

const indent = (level: number): string => "  ".repeat(level);

export const recursionTraceSim: SimDefinition<RecursionState> = {
  key: "sim-recursion-trace",
  label: "Recursion Trace",
  category: "algorithm",
  complexity: { time: "O(2^n)", space: "O(n)" },
  description:
    "Traces factorial or Fibonacci recursion, showing each call with indentation equal to call depth. Naive recursion without memoization.",
  placeholder: "function:factorial; n:5\nor\nfunction:fibonacci; n:6",
  parseInput(raw: string) {
    const result = parseRecursionInput(raw);
    if ("error" in result) return { input: null, error: result.error };
    return { input: result, error: null };
  },
  initialState(input: unknown): RecursionState {
    const typed = input as { kind: "factorial" | "fibonacci"; n: number } | null;
    return {
      kind: typed ? typed.kind : "fibonacci",
      n: typed ? typed.n : 0,
      calls: 0,
      maxDepth: 0,
      trace: [],
      callStack: [],
      currentCall: null,
      result: null,
      completed: false,
    };
  },
  generateFrames(input: unknown): SimFrame<RecursionState>[] {
    const typed = input as { kind: "factorial" | "fibonacci"; n: number } | null;
    const kind = typed ? typed.kind : "fibonacci";
    const n = typed ? typed.n : 0;
    const frames: SimFrame<RecursionState>[] = [
      {
        step: 0,
        operation: `${kind}(${n}) — initial call`,
        highlights: [],
        focus: null,
        state: { kind, n, calls: 0, maxDepth: 0, trace: [], callStack: [], currentCall: null, result: null, completed: false },
        snapshotId: "snap-0",
      },
    ];
    let calls = 0;
    let maxDepth = 0;
    const trace: string[] = [];
    const callStack: TraceCall[] = [];
    let step = 0;
    let result: number | null = null;

    const recordCall = (value: number, level: number): void => {
      calls += 1;
      maxDepth = Math.max(maxDepth, level);
      trace.push(`${indent(level)}${kind === "factorial" ? `factorial(${value})` : `fib(${value})`}`);
      callStack.push({ value, level });
      step += 1;
      frames.push({
        step,
        operation: `${indent(level)}call ${kind === "factorial" ? `factorial(${value})` : `fib(${value})`}`,
        highlights: [String(value)],
        focus: String(value),
        state: {
          kind, n, calls, maxDepth, trace: [...trace],
          callStack: [...callStack], currentCall: { value, level }, result, completed: false,
        },
        snapshotId: `snap-${step}`,
      });
    };

    const recordReturn = (value: number, level: number, returned: number): void => {
      callStack.pop();
      trace.push(`${indent(level)}→ ${returned}`);
      step += 1;
      frames.push({
        step,
        operation: `${indent(level)}return ${returned}`,
        highlights: [],
        focus: null,
        state: {
          kind, n, calls, maxDepth, trace: [...trace],
          callStack: [...callStack], currentCall: null, result, completed: false,
        },
        snapshotId: `snap-${step}`,
      });
    };

    const factorial = (value: number, level: number): number => {
      recordCall(value, level);
      if (value <= 1) {
        recordReturn(value, level, 1);
        return 1;
      }
      const sub = factorial(value - 1, level + 1);
      const returned = value * sub;
      recordReturn(value, level, returned);
      return returned;
    };

    const fibonacci = (value: number, level: number): number => {
      recordCall(value, level);
      if (value < 2) {
        recordReturn(value, level, value);
        return value;
      }
      const a = fibonacci(value - 1, level + 1);
      const b = fibonacci(value - 2, level + 1);
      const returned = a + b;
      recordReturn(value, level, returned);
      return returned;
    };

    result = kind === "factorial" ? factorial(n, 0) : fibonacci(n, 0);
    step += 1;
    frames.push({
      step,
      operation: `${kind}(${n}) = ${result}; ${calls} calls; maximum depth ${maxDepth}`,
      highlights: [],
      focus: null,
      state: { kind, n, calls, maxDepth, trace: [...trace], callStack: [], currentCall: null, result, completed: true },
      snapshotId: `snap-${step}`,
    });
    return frames;
  },
  viewType: "array",
};
