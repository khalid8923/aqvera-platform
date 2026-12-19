import { test, assert, assertEquals } from "./harness.ts";
import { arraySim } from "../data-structures/arrays.ts";
import { stackSim } from "../data-structures/stacks.ts";
import { queueSim } from "../data-structures/queues.ts";

test("array sim parse valid input", () => {
  const result = arraySim.parseInput("5, 2, 9, 1");
  assert(result.error === null);
  assert(result.input !== null);
});

test("array sim parse invalid input", () => {
  const result = arraySim.parseInput("a, b, c");
  assert(result.error !== null);
  assert(result.input === null);
});

test("array sim empty input", () => {
  const result = arraySim.parseInput("");
  assert(result.error === null);
});

test("array sim push/pop/insert/delete/set frames", () => {
  const frames = arraySim.generateFrames({ values: [5, 2], operations: [] });
  assertEquals(frames[0].state, { values: [5, 2] });
  assertEquals(frames[0].step, 0);

  const frames2 = arraySim.generateFrames({
    values: [1, 2, 3],
    operations: [
      { op: "push", args: ["9"] },
      { op: "pop", args: [] },
      { op: "insert", args: ["1", "4"] },
      { op: "delete", args: ["0"] },
      { op: "set", args: ["0", "99"] },
    ],
  });
  // 1 initial + 5 operations
  assertEquals(frames2.length, 6);
  // final state after all operations: [1,2,3] -> push 9 -> [1,2,3,9] -> pop -> [1,2,3] -> insert 4 at 1 -> [1,4,2,3] -> delete 0 -> [4,2,3] -> set 0 to 99 -> [99,2,3]
  const last = frames2[frames2.length - 1].state as { values: number[] };
  assertEquals(last.values, [99, 2, 3]);
  // highlight on last operation (set index 0)
  assertEquals(frames2[frames2.length - 1].highlights, ["0"]);
});

test("array sim out of range insert does not crash", () => {
  const frames = arraySim.generateFrames({
    values: [1, 2],
    operations: [{ op: "insert", args: ["5", "9"] }],
  });
  const last = frames[frames.length - 1];
  assert(last.operation.startsWith("Error:"), "should record error instead of crashing");
});

test("stack sim push/pop", () => {
  const frames = stackSim.generateFrames([
    { op: "push", value: 5 },
    { op: "push", value: 3 },
    { op: "pop", value: undefined },
  ]);
  assertEquals(frames.length, 4);
  const last = frames[frames.length - 1].state as { stack: number[] };
  assertEquals(last.stack, [5]);
});

test("stack sim pop empty errors", () => {
  const frames = stackSim.generateFrames([{ op: "pop", value: undefined }]);
  const last = frames[frames.length - 1];
  assert(last.operation.startsWith("Error:"), "pop empty should error");
});

test("stack sim parse unknown op errors", () => {
  const result = stackSim.parseInput("FOO:5");
  assert(result.error !== null);
});

test("queue sim enqueue/dequeue", () => {
  const frames = queueSim.generateFrames([
    { op: "enqueue", value: 1 },
    { op: "enqueue", value: 2 },
    { op: "dequeue", value: undefined },
  ]);
  assertEquals(frames.length, 4);
  const last = frames[frames.length - 1].state as { queue: number[] };
  assertEquals(last.queue, [2]);
});

test("queue sim dequeue empty errors", () => {
  const frames = queueSim.generateFrames([{ op: "dequeue", value: undefined }]);
  const last = frames[frames.length - 1];
  assert(last.operation.startsWith("Error:"), "dequeue empty should error");
});
