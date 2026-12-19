import { printResults } from "./harness.ts";

// Importing each test module executes its test() registrations synchronously.
import "./engine.test.ts";
import "./data-structures-basic.test.ts";
import "./data-structures-trees-graphs.test.ts";
import "./algorithms-search-sort.test.ts";
import "./algorithms-graph-recursion.test.ts";
import "./registry.test.ts";

const exitCode = printResults();
process.exit(exitCode);
