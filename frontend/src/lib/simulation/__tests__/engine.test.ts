import { test, assert, assertEquals, assertNotEquals, assertThrows } from "./harness.ts";
import { createEngine, DEFAULT_SPEED_MS } from "../engine.ts";
import { arraySim } from "../data-structures/arrays.ts";

test("engine loads valid input and produces frames", () => {
  const engine = createEngine(arraySim);
  const result = engine.load("5, 2, 9, 1");
  assert(result.ok, "load should succeed");
  assert(result.totalSteps !== null && result.totalSteps > 0, "should have at least one frame");
  const state = engine.getState();
  assertEquals(state.status, "idle");
  assertEquals(state.currentStep, 0);
  assertEquals(state.totalSteps, result.totalSteps);
  assert(state.frame !== null, "frame should exist");
  engine.destroy();
});

test("engine reports invalid input", () => {
  const engine = createEngine(arraySim);
  const result = engine.load("not numbers");
  assert(!result.ok, "load should fail for invalid input");
  assert(result.error !== null, "error should be set");
  const state = engine.getState();
  assertEquals(state.totalSteps, 0);
  engine.destroy();
});

test("engine step forward and backward", () => {
  const engine = createEngine(arraySim);
  engine.load("5, 2, 9, 1; push:7, pop");
  const total = engine.getState().totalSteps;
  assert(total > 2, "should have multiple steps");
  assert(engine.stepForward(), "step forward should move");
  assertEquals(engine.getState().currentStep, 1);
  assert(engine.stepForward(), "step forward again");
  assertEquals(engine.getState().currentStep, 2);
  assert(engine.stepBackward(), "step backward should move");
  assertEquals(engine.getState().currentStep, 1);
  engine.destroy();
});

test("engine cannot step past boundaries", () => {
  const engine = createEngine(arraySim);
  engine.load("5, 2, 9, 1");
  const last = engine.getState().totalSteps - 1;
  for (let i = 0; i < last + 5; i += 1) engine.stepForward();
  assertEquals(engine.getState().currentStep, last, "should clamp at end");
  for (let i = 0; i < last + 5; i += 1) engine.stepBackward();
  assertEquals(engine.getState().currentStep, 0, "should clamp at start");
  engine.destroy();
});

test("engine reset returns to step 0", () => {
  const engine = createEngine(arraySim);
  engine.load("5, 2, 9, 1; push:7");
  engine.stepForward();
  engine.stepForward();
  assert(engine.getState().currentStep > 0);
  engine.reset();
  assertEquals(engine.getState().currentStep, 0);
  assertEquals(engine.getState().status, "idle");
  engine.destroy();
});

test("engine play and pause", () => {
  const engine = createEngine(arraySim);
  engine.load("5, 2, 9, 1; push:7");
  assertEquals(engine.getState().status, "idle");
  engine.play();
  assertEquals(engine.getState().status, "running");
  engine.pause();
  assertEquals(engine.getState().status, "paused");
  engine.destroy();
});

test("engine goToStep", () => {
  const engine = createEngine(arraySim);
  engine.load("5, 2, 9, 1; push:7, pop");
  engine.goToStep(2);
  assertEquals(engine.getState().currentStep, 2);
  engine.goToStep(1000);
  assertEquals(engine.getState().currentStep, engine.getState().totalSteps - 1);
  engine.goToStep(-5);
  assertEquals(engine.getState().currentStep, 0);
  engine.destroy();
});

test("engine setSpeed clamps", () => {
  const engine = createEngine(arraySim);
  engine.load("5, 2, 9, 1");
  engine.setSpeed(50);
  assertEquals(engine.getState().speed, 100);
  engine.setSpeed(99999);
  assertEquals(engine.getState().speed, 2000);
  engine.setSpeed(700);
  assertEquals(engine.getState().speed, DEFAULT_SPEED_MS);
  engine.destroy();
});

test("engine deterministic replay produces identical frames", () => {
  const engine1 = createEngine(arraySim);
  const engine2 = createEngine(arraySim);
  engine1.load("5, 2, 9, 1, 3; push:6, delete:2");
  engine2.load("5, 2, 9, 1, 3; push:6, delete:2");
  const state1 = engine1.getState();
  const state2 = engine2.getState();
  assertEquals(state1.totalSteps, state2.totalSteps);
  for (let i = 0; i < state1.totalSteps; i += 1) {
    engine1.goToStep(i);
    engine2.goToStep(i);
    const f1 = engine1.getState().frame;
    const f2 = engine2.getState().frame;
    assertEquals(f1?.operation, f2?.operation, `step ${i} operation`);
    assertEquals(JSON.stringify(f1?.state), JSON.stringify(f2?.state), `step ${i} state`);
  }
  engine1.destroy();
  engine2.destroy();
});

test("engine snapshot navigation is consistent", () => {
  const engine = createEngine(arraySim);
  engine.load("5, 2, 9, 1; push:7");
  const steps = engine.getState().totalSteps;
  const snapshots: Array<{ step: number; operation: string }> = [];
  for (let i = 0; i < steps; i += 1) {
    engine.goToStep(i);
    const f = engine.getState().frame;
    snapshots.push({ step: f!.step, operation: f!.operation });
  }
  // Replay in reverse order yields the same snapshot contents.
  for (let i = steps - 1; i >= 0; i -= 1) {
    engine.goToStep(i);
    const f = engine.getState().frame;
    assertEquals(f!.step, snapshots[i].step);
    assertEquals(f!.operation, snapshots[i].operation);
  }
  engine.destroy();
});
