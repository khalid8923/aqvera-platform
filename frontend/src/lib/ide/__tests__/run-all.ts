import { printResults } from "./harness.ts";

import "./workspace.test.ts";
import "./context.test.ts";
import "./languages.test.ts";

const exitCode = printResults();
process.exit(exitCode);
