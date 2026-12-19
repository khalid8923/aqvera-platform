import type {
  Engine,
  EngineState,
  SimDefinition,
  SimFrame,
  SimStatus,
} from "./types.ts";

export { DEFAULT_SPEED_MS, MIN_SPEED_MS, MAX_SPEED_MS } from "./types.ts";

const clamp = (value: number, min: number, max: number) =>
  Math.min(Math.max(value, min), max);

export function createEngine<TState = unknown>(
  definition: SimDefinition<TState>,
): Engine<TState> {
  let frames: SimFrame<TState>[] = [];
  let currentStep = 0;
  let status: SimStatus = "idle";
  let speed = 700;
  let input = "";
  let timer: ReturnType<typeof setTimeout> | null = null;
  const listeners = new Set<(state: EngineState<TState>) => void>();

  const emit = (): void => {
    const frame = frames[currentStep] ?? null;
    const state: EngineState<TState> = {
      status,
      currentStep,
      totalSteps: frames.length,
      frame,
      speed,
      input,
      isAtStart: currentStep <= 0,
      isAtEnd: currentStep >= frames.length - 1,
      definitionKey: definition.key,
    };
    for (const listener of listeners) {
      listener(state);
    }
  };

  const clearTimer = (): void => {
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
    }
  };

  const recomputeBounds = (): void => {
    if (frames.length === 0) {
      currentStep = 0;
      return;
    }
    if (currentStep < 0) currentStep = 0;
    if (currentStep >= frames.length) currentStep = frames.length - 1;
  };

  const normalizeFrames = (
    nextFrames: SimFrame<TState>[],
  ): SimFrame<TState>[] =>
    nextFrames.map((frame, index) => ({
      ...frame,
      step: index,
      snapshotId: `snap-${index}`,
    }));

  function load(rawInput: string): {
    ok: boolean;
    error: string | null;
    totalSteps: number;
  } {
    clearTimer();
    status = "idle";
    currentStep = 0;
    input = rawInput;

    const parsed = definition.parseInput(rawInput);
    if (parsed.error !== null) {
      frames = [];
      emit();
      return { ok: false, error: parsed.error, totalSteps: 0 };
    }

    let nextFrames = definition.generateFrames(parsed.input);
    if (nextFrames.length === 0) {
      nextFrames = [
        {
          step: 0,
          operation: "Initial state",
          highlights: [],
          focus: null,
          state: definition.initialState(parsed.input),
          snapshotId: "snap-0",
        },
      ];
    }

    frames = normalizeFrames(nextFrames);
    recomputeBounds();
    status = "idle";
    emit();
    return { ok: true, error: null, totalSteps: frames.length };
  }

  function play(): void {
    if (frames.length === 0) return;
    if (status === "running") return;
    status = "running";
    emit();
    const tick = (): void => {
      if (status !== "running") return;
      if (currentStep >= frames.length - 1) {
        status = "completed";
        clearTimer();
        emit();
        return;
      }
      currentStep += 1;
      emit();
      timer = setTimeout(tick, speed);
    };
    timer = setTimeout(tick, speed);
  }

  function pause(): void {
    if (status !== "running") return;
    status = "paused";
    clearTimer();
    emit();
  }

  function stepForward(): boolean {
    if (frames.length === 0) return false;
    if (currentStep >= frames.length - 1) return false;
    clearTimer();
    status = "paused";
    currentStep += 1;
    emit();
    return true;
  }

  function stepBackward(): boolean {
    if (frames.length === 0) return false;
    if (currentStep <= 0) return false;
    clearTimer();
    status = "paused";
    currentStep -= 1;
    emit();
    return true;
  }

  function reset(): void {
    clearTimer();
    status = "idle";
    currentStep = 0;
    emit();
  }

  function setSpeed(ms: number): void {
    speed = clamp(ms, 100, 2000);
    emit();
  }

  function goToStep(step: number): void {
    if (frames.length === 0) return;
    clearTimer();
    status = "paused";
    currentStep = clamp(step, 0, frames.length - 1);
    emit();
  }

  function getState(): EngineState<TState> {
    const frame = frames[currentStep] ?? null;
    return {
      status,
      currentStep,
      totalSteps: frames.length,
      frame,
      speed,
      input,
      isAtStart: currentStep <= 0,
      isAtEnd: currentStep >= frames.length - 1,
      definitionKey: definition.key,
    };
  }

  function subscribe(
    listener: (state: EngineState<TState>) => void,
  ): () => void {
    listeners.add(listener);
    emit();
    return () => {
      listeners.delete(listener);
    };
  }

  function destroy(): void {
    clearTimer();
    listeners.clear();
  }

  return {
    definition,
    load,
    play,
    pause,
    stepForward,
    stepBackward,
    reset,
    setSpeed,
    goToStep,
    getState,
    subscribe,
    destroy,
  };
}
