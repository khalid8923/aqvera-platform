// Minimal synchronous test harness for Node (no vitest/jest installed).
// Exports test/assert helpers used by the simulation test files.

export type TestResult = { name: string; ok: boolean; error?: string };

const results: TestResult[] = [];

export function test(name: string, fn: () => void): void {
  const index = results.length;
  results.push({ name, ok: false, error: undefined });
  try {
    fn();
    results[index].ok = true;
  } catch (error) {
    results[index].error = error instanceof Error ? error.message : String(error);
  }
}

export function assert(condition: boolean, message?: string): void {
  if (!condition) throw new Error(message || "Assertion failed");
}

export function assertEquals(actual: unknown, expected: unknown, message?: string): void {
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(
      `${message || "Assertion failed"}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(actual)}`,
    );
  }
}

export function assertNotEquals(actual: unknown, expected: unknown, message?: string): void {
  if (JSON.stringify(actual) === JSON.stringify(expected)) {
    throw new Error(`${message || "Assertion failed"}: values should differ but got ${JSON.stringify(actual)}`);
  }
}

export function assertThrows(fn: () => void, message?: string): void {
  let threw = false;
  try {
    fn();
  } catch {
    threw = true;
  }
  if (!threw) throw new Error(message || "Expected function to throw");
}

export function printResults(): number {
  let failures = 0;
  for (const result of results) {
    if (result.ok) {
      console.log(`PASS ${result.name}`);
    } else {
      failures += 1;
      console.error(`FAIL ${result.name}: ${result.error}`);
    }
  }
  const passed = results.length - failures;
  console.log(`\n${passed}/${results.length} tests passed`);
  return failures > 0 ? 1 : 0;
}
