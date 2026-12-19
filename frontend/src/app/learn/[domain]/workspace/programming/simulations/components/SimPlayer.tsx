"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { createEngine, type Engine, type EngineState, type SimDefinition } from "@/lib/simulation";
import { SimControls } from "./SimControls";
import { SimStepInfo } from "./SimStepInfo";
import { SimViewer } from "./SimViewer";
import { Button } from "@/components/Button";
import { Alert } from "@/components/Alert";

const DEFAULT_INPUTS: Record<string, string> = {
  "sim-array": "5, 2, 9, 1, 3",
  "sim-stack": "PUSH:5, PUSH:3, PUSH:2, POP, PUSH:4, POP",
  "sim-queue": "ENQUEUE:5, ENQUEUE:3, DEQUEUE, ENQUEUE:2, DEQUEUE, DEQUEUE",
  "sim-linked-list": "1, 2, 3",
  "sim-binary-tree": "INSERT:5, INSERT:3, INSERT:7, INSERT:2, INSERT:4",
  "sim-binary-search-tree": "INSERT:5, INSERT:3, INSERT:7, INSERT:2, INSERT:4",
  "sim-graph": "ADD-NODE:A, ADD-NODE:B, ADD-NODE:C, ADD-NODE:D, ADD-EDGE:A-B, ADD-EDGE:B-C, ADD-EDGE:C-D",
  "sim-linear-search": "5, 2, 9, 1, 3; 9",
  "sim-binary-search": "1, 3, 5, 7, 9, 11, 13; 9",
  "sim-bubble-sort": "5, 2, 9, 1, 3",
  "sim-selection-sort": "5, 2, 9, 1, 3",
  "sim-insertion-sort": "5, 2, 9, 1, 3",
  "sim-merge-sort": "5, 2, 9, 1, 3",
  "sim-quick-sort": "5, 2, 9, 1, 3",
  "sim-bfs": "A:B,C; B:D,E; C:F; D:G",
  "sim-dfs": "A:B,C; B:D,E; C:F; D:G",
  "sim-dijkstra": "A-B:4, A-C:2, C-B:1, B-D:5, C-D:8, D-E:2",
  "sim-recursion-trace": "function:factorial; n:5",
};

interface SimPlayerProps {
  definition: SimDefinition;
}

export function SimPlayer({ definition }: SimPlayerProps) {
  const engineRef = useRef<Engine | null>(null);
  const [engineState, setEngineState] = useState<EngineState | null>(null);
  const [input, setInput] = useState(DEFAULT_INPUTS[definition.key] ?? "");
  const [error, setError] = useState("");

  // Create the engine once and subscribe to its state (external subscription callback).
  useEffect(() => {
    const engine = createEngine(definition);
    engineRef.current = engine;
    const unsubscribe = engine.subscribe((state) => setEngineState(state));
    return () => {
      unsubscribe();
      engine.destroy();
    };
  }, [definition]);

  // Re-run the simulation whenever the input changes (engine-internal, no React state).
  useEffect(() => {
    if (!engineRef.current) return;
    engineRef.current.load(input);
  }, [input]);

  const loaded = engineState ? engineState.totalSteps > 0 : false;

  const handleLoad = useCallback(() => {
    if (!engineRef.current) return;
    setError("");
    const result = engineRef.current.load(input);
    if (!result.ok) setError(`Invalid input: ${result.error}`);
  }, [input]);

  const handlePlay = useCallback(() => {
    if (!engineRef.current) return;
    if (engineState?.status === "running") engineRef.current.pause();
    else engineRef.current.play();
  }, [engineState?.status]);

  const handleStepForward = useCallback(() => {
    if (!engineRef.current) return;
    engineRef.current.stepForward();
  }, []);

  const handleStepBackward = useCallback(() => {
    if (!engineRef.current) return;
    engineRef.current.stepBackward();
  }, []);

  const handleReset = useCallback(() => {
    if (!engineRef.current) return;
    engineRef.current.reset();
    setError("");
  }, []);

  const handleSetSpeed = useCallback((ms: number) => {
    if (!engineRef.current) return;
    engineRef.current.setSpeed(ms);
  }, []);

  const handleKeyDown = useCallback(
    (event: KeyboardEvent) => {
      if (!engineRef.current) return;
      if (event.code === "Space") {
        event.preventDefault();
        handlePlay();
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        handleStepForward();
      } else if (event.key === "ArrowLeft") {
        event.preventDefault();
        handleStepBackward();
      } else if (event.key === "Home") {
        event.preventDefault();
        handleReset();
      } else if (event.key === "Escape") {
        event.preventDefault();
        if (engineState?.status === "running") engineRef.current!.pause();
      }
    },
    [handlePlay, handleStepForward, handleStepBackward, handleReset, engineState?.status],
  );

  useEffect(() => {
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown]);

  const state = engineState;
  const frame = state?.frame ?? null;

  return (
    <div className="space-y-6">
      <div className="bg-card border border-border rounded-xl p-5">
        <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
          <div>
            <label className="block text-sm font-semibold text-ink mb-2">Input</label>
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={definition.placeholder}
              className="w-full min-h-[100px] rounded-md border border-border bg-white text-ink px-3 py-2 text-sm font-mono focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/40"
            />
            <p className="text-xs text-muted mt-1">{definition.placeholder}</p>
          </div>
          <div className="flex flex-col lg:flex-row gap-3 items-end lg:items-start">
            <Button variant="primary" onClick={handleLoad} disabled={!loaded}>
              {loaded ? "Reload" : "Load input"}
            </Button>
            <Button variant="outline" onClick={() => setInput(DEFAULT_INPUTS[definition.key] ?? "")} size="sm">
              Example
            </Button>
          </div>
        </div>
        {error && <Alert tone="error" title="Invalid input">{error}</Alert>}
        {!loaded && !error && (
          <Alert tone="info" title="Get started">
            Enter input above and click &quot;Load input&quot; to initialize the simulation.
          </Alert>
        )}
      </div>

      {loaded && (
        <>
          <SimControls
            status={state!.status}
            currentStep={state!.currentStep}
            totalSteps={state!.totalSteps}
            speed={state!.speed}
            isAtStart={state!.isAtStart}
            isAtEnd={state!.isAtEnd}
            onPlay={handlePlay}
            onPause={() => engineRef.current!.pause()}
            onStepForward={handleStepForward}
            onStepBackward={handleStepBackward}
            onReset={handleReset}
            onSetSpeed={handleSetSpeed}
          />
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7">
              <div className="bg-card border border-border rounded-xl p-5 min-h-[320px] flex flex-col items-center justify-center">
                <SimViewer definition={definition} state={frame?.state ?? null} frame={frame} />
              </div>
            </div>
            <div className="lg:col-span-5">
              <SimStepInfo definition={definition} frame={frame} currentStep={state!.currentStep} totalSteps={state!.totalSteps} />
            </div>
          </div>
        </>
      )}
    </div>
  );
}
