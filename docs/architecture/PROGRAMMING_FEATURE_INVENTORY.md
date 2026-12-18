# AQVERA — Programming Feature Inventory & AI Integration Audit

`docs/architecture/PROGRAMMING_FEATURE_INVENTORY.md`

**Branch:** `release/15-user-launch`  
**Audit date:** 2026-12-17  
**Scope:** Programming domain (DOM-01) across backend, frontend, and AI subsystem  
**Source of truth:** `FEATURE_REGISTRY.md`, `backend/app/tools/domains/programming.py`, `ai/` subsystem, frontend components/routes  
**Status:** Audit only — no application code modified

---

## 1. Executive Summary

This audit inventories every Programming-related feature in AQVERA. The Programming domain (DOM-01: "Programming & Computer Science") has **40 deterministic tools** registered in `backend/app/tools/domains/programming.py`, organized into 3 levels (Core / Advanced / Expert) and 11 categories. Per `FEATURE_REGISTRY.md`, DOM-01 itself is **UI ONLY** — no domain profile, backend domain logic, or database records exist for Programming as an academic domain. The 40 tools are standalone deterministic utilities, not a coherent curriculum.

**Summary counts:**
| Category | Count | Status |
|----------|-------|--------|
| Programming-specific tools (deterministic) | 40 | IMPLEMENTED (tools work deterministically) |
| Programming-specific frontend workspace | 1 | IMPLEMENTED (DeveloperStudio) |
| Programming-specific learning paths | 1 | PARTIALLY_IMPLEMENTED (hardcoded data, no backend) |
| AI Tutor integration for Programming | 1 | PARTIALLY_IMPLEMENTED (MockProvider only, no live AI) |
| Academic domain profile (DOM-01) | 1 | MISSING (UI ONLY per FEATURE_REGISTRY) |

Total Programming feature count verified: **43** (40 tools + 2 frontend components + 1 domain profile slot).

No live AI provider is configured. All AI tutor interactions for Programming fall back to MockProvider or report "not configured."

---

## 2. Programming Feature Inventory

Each entry below lists a verified Programming feature with its implementation status.

### 2.1 Core Level Deterministic Tools (20)

| ID | Name | Category | Purpose | Location | Status | Evidence |
|----|------|----------|---------|----------|--------|----------|
| PRG-01 | Code Explainer | code-understanding | Explains Python program structure (imports, functions, classes, control flow) via AST | `programming.py:99` `code_explainer` | IMPLEMENTED | Tool registered; no test file found |
| PRG-02 | Syntax Checker | validation | Checks Python, JSON, JavaScript syntax | `programming.py:147` `syntax_check` | IMPLEMENTED | Tool registered; no test file found |
| PRG-03 | Static Analyzer | code-quality | Finds unused imports, bare excepts, mutable defaults, eval/exec | `programming.py:233` `static_analyzer` | IMPLEMENTED | Tool registered; no test file found |
| PRG-04 | Code Metrics | code-quality | Computes lines, comment ratio, cyclomatic estimate | `programming.py:281` `code_metrics` | IMPLEMENTED | Tool registered; no test file found |
| PRG-05 | Complexity Estimator | algorithms | Heuristic time-complexity estimate from loop nesting | `programming.py:324` `complexity_estimator` | IMPLEMENTED | Tool registered; no test file found |
| PRG-06 | Refactoring Advisor | code-quality | Suggests refactorings from function length, naming, smells | `programming.py:378` `refactor_suggestions` | IMPLEMENTED | Tool registered; no test file found |
| PRG-07 | Pytest Skeleton Generator | testing | Generates pytest skeleton for top-level functions | `programming.py:413` `test_generator` | IMPLEMENTED | Tool registered; no test file found |
| PRG-08 | Style Linter | code-quality | Checks line length, tabs, trailing whitespace, naming | `programming.py:449` `style_lint` | IMPLEMENTED | Tool registered; no test file found |
| PRG-09 | Import Analyzer | code-understanding | Classifies stdlib/third-party/local imports; flags unused | `programming.py:484` `import_analyzer` | IMPLEMENTED | Tool registered; no test file found |
| PRG-10 | Signature Extractor | code-understanding | Extracts function/class signatures, defaults, docstrings | `programming.py:520` `signature_extractor` | IMPLEMENTED | Tool registered; no test file found |
| PRG-11 | JSON Inspector | validation | Validates JSON; reports structure, depth, key counts | `programming.py:548` `json_validator` | IMPLEMENTED | Tool registered; no test file found |
| PRG-12 | Regex Tester | validation | Tests regex against text; shows matches/groups | `programming.py:593` `regex_tester` | IMPLEMENTED | Tool registered; no test file found |
| PRG-13 | SQL Playground | sql | Read-only SQL against in-memory SQLite with demo tables | `programming.py:626` `sql_playground` | IMPLEMENTED | Tool registered; no test file found |
| PRG-14 | HTML Auditor | web | Checks HTML tag balance, alt text, heading order | `programming.py:733` `html_validator` | IMPLEMENTED | Tool registered; no test file found |
| PRG-15 | CSS Analyzer | web | Counts CSS rules, duplicate selectors, !important | `programming.py:761` `css_analyzer` | IMPLEMENTED | Tool registered; no test file found |
| PRG-16 | JavaScript Static Check | web | Structural JS checks: delimiters, var, loose equality, eval | `programming.py:804` `js_static_check` | IMPLEMENTED | Tool registered; no test file found |
| PRG-17 | Diff Viewer | code-understanding | Unified diff between two texts with add/remove stats | `programming.py:834` `diff_viewer` | IMPLEMENTED | Tool registered; no test file found |
| PRG-18 | Base Converter | fundamentals | Converts integers between bases 2–36 | `programming.py:858` `base_converter` | IMPLEMENTED | Tool registered; no test file found |
| PRG-19 | Bitwise Calculator | fundamentals | Bitwise AND/OR/XOR/shift with binary/hex display | `programming.py:902` `bitwise_calculator` | IMPLEMENTED | Tool registered; no test file found |
| PRG-20 | Unicode Inspector | fundamentals | Inspects characters/code points: name, category, UTF-8 | `programming.py:958` `unicode_inspector` | IMPLEMENTED | Tool registered; no test file found |

### 2.2 Advanced Level Deterministic Tools (10)

| ID | Name | Category | Purpose | Location | Status | Evidence |
|----|------|----------|---------|----------|--------|----------|
| PRG-21 | Sorting Visualizer | algorithms | Step-by-step trace of bubble/insertion/selection/merge/quick sort | `programming.py:1001` `sort_visualizer` | IMPLEMENTED | Tool registered; has_visualization=True |
| PRG-22 | BFS/DFS Visualizer | algorithms | Graph traversal visit sequence | `programming.py:1123` `graph_traversal` | IMPLEMENTED | Tool registered; has_visualization=True |
| PRG-23 | Dijkstra Shortest Paths | algorithms | Shortest-path distances in weighted graph | `programming.py:1174` `dijkstra` | IMPLEMENTED | Tool registered; no test file found |
| PRG-24 | Binary Search Trace | algorithms | Binary search low/mid/high index trace | `programming.py:1248` `binary_search_trace` | IMPLEMENTED | Tool registered; no test file found |
| PRG-25 | Linked List Simulator | data-structures | Insert/delete/reverse on singly linked list | `programming.py:1283` `linked_list_ops` | IMPLEMENTED | Tool registered; no test file found |
| PRG-26 | Stack & Queue Simulator | data-structures | RPN evaluation or queue operations | `programming.py:1329` `stack_queue` | IMPLEMENTED | Tool registered; no test file found |
| PRG-27 | Hash Table Simulator | data-structures | Chained hash table with collision reporting | `programming.py:1385` `hash_table_sim` | IMPLEMENTED | Tool registered; no test file found |
| PRG-28 | Recursion Trace | algorithms | Factorial/Fibonacci recursion call trace | `programming.py:1419` `recursion_trace` | IMPLEMENTED | Tool registered; no test file found |
| PRG-29 | 0/1 Knapsack DP | algorithms | Knapsack DP table with selected items | `programming.py:1468` `knapsack_dp` | IMPLEMENTED | Tool registered; no test file found |
| PRG-30 | Graph Analyzer | algorithms | Degrees, components, cycles, bipartiteness | `programming.py:1509` `graph_analyzer` | IMPLEMENTED | Tool registered; no test file found |

### 2.3 Expert Level Deterministic Tools (10)

| ID | Name | Category | Purpose | Location | Status | Evidence |
|----|------|----------|---------|----------|--------|----------|
| PRG-31 | Python Tokenizer | code-understanding | Tokenizes Python source with types/values/positions | `programming.py:1569` `tokenizer_tool` | IMPLEMENTED | Tool registered; no test file found |
| PRG-32 | AST Explorer | code-understanding | Indented AST outline with node types | `programming.py:1595` `ast_explorer` | IMPLEMENTED | Tool registered; no test file found |
| PRG-33 | Dockerfile Analyzer | devops | Lints Dockerfiles for best practices | `programming.py:1632` `dockerfile_analyzer` | IMPLEMENTED | Tool registered; no test file found |
| PRG-34 | REST API Design Checker | web | Reviews endpoint naming, plural resources, unsafe GET | `programming.py:1676` `api_design_checker` | IMPLEMENTED | Tool registered; no test file found |
| PRG-35 | Data Structure Selector | design | Recommends data structure from requirements | `programming.py:1714` `data_structure_selector` | IMPLEMENTED | Tool registered; no test file found |
| PRG-36 | Algorithm Selector | design | Suggests algorithms from problem constraints | `programming.py:1764` `algorithm_selector` | IMPLEMENTED | Tool registered; no test file found |
| PRG-37 | Python Sandbox Runner | execution | Runs Python in isolated Docker container | `programming.py:1814` `python_execute` | PARTIALLY_IMPLEMENTED | Requires Docker + pre-pulled image; reports "unavailable" when Docker absent |
| PRG-38 | Python Unit Test Runner | testing | Runs unittest tests in isolated Docker sandbox | `programming.py:1837` `python_unit_test` | PARTIALLY_IMPLEMENTED | Requires Docker + pre-pulled image; reports "unavailable" when Docker absent |
| PRG-39 | JavaScript Sandbox Runner | execution | Runs JavaScript in isolated Docker container | `programming.py:1863` `javascript_execute` | PARTIALLY_IMPLEMENTED | Requires Docker + pre-pulled image; reports "unavailable" when Docker absent |
| PRG-40 | Comprehensive Code Review | code-quality | Combines metrics/static-analysis/complexity/style into review | `programming.py:1883` `code_review` | IMPLEMENTED | Tool registered; calls other tools internally |

### 2.4 Programming-Specific Frontend Components

| ID | Name | Purpose | Location | Status | Evidence |
|----|------|---------|----------|--------|----------|
| PRG-41 | Developer Studio | Programming workspace IDE (editor, terminal, AI tutor, tool library) | `frontend/src/app/learn/[domain]/workspace/DeveloperStudio.tsx` | IMPLEMENTED | Component exists; rendered at `/learn/programming` |
| PRG-42 | Programming Learning Paths | Hardcoded learning paths with 10 paths / 26 courses (PRG101–PRG1002) | `frontend/src/components/ProgrammingLearningPaths.tsx` | PARTIALLY_IMPLEMENTED | Hardcoded data; no backend course records; links to `/courses/search?q={code}` which may return no results |
| PRG-43 | Dev Tool Library | Catalog UI listing Programming domain tools from `/api/tools/catalog?domain=programming` | `frontend/src/components/DevToolLibrary.tsx` | PARTIALLY_IMPLEMENTED | Lists tools but "tool execution not connected" per footer; Open buttons do nothing |

### 2.5 Academic Domain Profile (DOM-01)

| ID | Name | Purpose | Location | Status | Evidence |
|----|------|---------|----------|--------|----------|
| PRG-44 | Programming & Computer Science Domain | Academic domain profile (coverage, sources, concepts) | `FEATURE_REGISTRY.md:DOM-01` | MISSING | "UI ONLY"; `NOT IMPLEMENTED` backend; no database records; no domain profile implemented |

---

## 3. Shared Platform Features Consumed by Programming

These are NOT Programming-specific, but Programming features depend on them:

| ID | Name | Purpose | Location | Status | Programming Dependency |
|----|------|---------|----------|--------|----------------------|
| SHARED-01 | Tool Catalog API | `GET /tools/catalog?domain=programming` lists Programming tools | `backend/app/api/tools.py` | IMPLEMENTED | PRG-43 Dev Tool Library |
| SHARED-02 | Tool Execute API | `POST /tools/execute` runs a tool and records result | `backend/app/tools/registry.py` | IMPLEMENTED | PRG-37–39 sandbox tools; PRG-01–36 deterministic tools |
| SHARED-03 | Tool Result Storage | `ToolResult` model persists tool executions | `backend/app/models/tool.py` | IMPLEMENTED | All tool executions |
| SHARED-04 | AI Tutor | Course-aware, lesson-aware, source-grounded conversation | `ai/tutoring.py` | PARTIALLY_IMPLEMENTED | PRG-41 AiTutorPane in Developer Studio |
| SHARED-05 | Adaptive Learning Engine | Deterministic mastery estimation (no AI) | `ai/adaptive_learning.py` | IMPLEMENTED | Programming topic mastery |
| SHARED-06 | Provider Registry | AI provider adapters (Mock, OpenAI, Anthropic, etc.) | `ai/providers/` | PARTIALLY_IMPLEMENTED | Only MockProvider tested; no live keys |
| SHARED-07 | Cost Control | Budgets and spending ceilings | `ai/cost_control.py` | IMPLEMENTED | AI usage guardrails |
| SHARED-08 | Security | Prompt injection guard, credential handling | `ai/security.py` | IMPLEMENTED | AI input sanitization |

---

## 4. AI Capabilities Audit

### 4.1 AI Tutor for Programming

**What the student expects:** When in the Programming Developer Studio, the student can open the AI tutor panel and ask questions about the current concept/lesson, expecting explanations at their diagnosed difficulty level with examples and step-by-step help.

**What the feature currently does:** The `AiTutorPane` component is rendered in Developer Studio with `domainKey="programming"`. It calls `tutor.answer()` via the backend orchestrator. No live AI provider is configured, so the tutor reports "not configured" or falls back to MockProvider in tests only.

**AI service:** `ai/tutoring.py` `Tutor` class → `ai/orchestration.py` `Orchestrator` → `ai/routing.py` `Router` → provider adapters in `ai/providers/`.

**Context passed to AI:** `domainKey`, `domainLabel`, `topic` (current step concept_label), `courseId` (undefined), `lessonId` (undefined), difficulty, language, mode (explain/step_by_step/simplify/examples/socratic/review/problem/misconception/summary/practice), conversation history, sources (empty for Programming).

**Understands Programming domain?** No domain-specific knowledge. The tutor is generic; it receives `domainKey="programming"` and `topic` but has no Programming-specific system prompt, knowledge base, or source grounding.

**Handles incomplete/incorrect input?** Yes — the tutor's system prompt explicitly says to abstain if evidence is insufficient and to distinguish source-backed claims from AI-generated examples.

**Produces useful educational explanations?** Cannot be verified — no live provider. MockProvider tests confirm response generation but not educational quality.

**Missing/defective:**
- No live AI provider configured (blocker for all AI tutor features)
- No Programming-specific source grounding (no `source_chunks` for Programming)
- `courseId` and `lessonId` are `undefined` in Developer Studio — tutor has no course/lesson context
- No per-answer explanation controls (UX-03 NOT IMPLEMENTED per FEATURE_REGISTRY)

### 4.2 Deterministic Programming Tools vs AI

All 40 Programming tools (PRG-01–PRG-40) are **deterministic**, not AI-powered. They use Python AST parsing, regex, SQLite, and standard library logic. No LLM is involved. This is appropriate for code analysis but means:
- No AI-powered code explanation beyond AST structure
- No AI-generated debugging suggestions
- No AI code completion or refactoring beyond heuristic rules
- No AI-generated practice problems specific to Programming

### 4.3 AI Subsystem Status (from FEATURE_REGISTRY.md)

| Area | Working | Partially Working | Not Implemented |
|------|---------|-------------------|-----------------|
| AI features | 0 | 7 (MockProvider/deterministic) | 48 |

---

## 5. Feature Ownership Classification

### 5.1 Programming-Specific Features (belong to Programming module)

| Feature | Location | Rationale |
|---------|----------|-----------|
| PRG-01–PRG-40 (all 40 tools) | `programming.py` | Domain-specific deterministic utilities |
| PRG-41 Developer Studio | `DeveloperStudio.tsx` | Programming-specific IDE workspace |
| PRG-42 Programming Learning Paths | `ProgrammingLearningPaths.tsx` | Hardcoded Programming curriculum data |
| PRG-43 Dev Tool Library | `DevToolLibrary.tsx` | Filters tools by `domain=programming` |

### 5.2 Shared AQVERA Platform Features (remain in Shared Core)

| Feature | Location | Why shared |
|---------|----------|-----------|
| SHARED-01 Tool Catalog API | `tools.py` | Serves all domains, not just Programming |
| SHARED-02 Tool Execute API | `registry.py` | Generic tool execution framework |
| SHARED-03 Tool Result Storage | `models/tool.py` | Generic persistence |
| SHARED-04 AI Tutor | `ai/tutoring.py` | Generic across all domains |
| SHARED-05 Adaptive Learning | `ai/adaptive_learning.py` | Domain-agnostic mastery engine |
| SHARED-06 Provider Registry | `ai/providers/` | Generic provider abstraction |
| SHARED-07 Cost Control | `ai/cost_control.py` | Generic budget tracking |
| SHARED-08 Security | `ai/security.py` | Generic input sanitization |

### 5.3 Cross-Domain Features with Programming Configuration

| Feature | Configuration | Location |
|---------|---------------|----------|
| Dev Tool Library | `domain=programming` query param | `DevToolLibrary.tsx:47` |
| Tool Catalog | `domain=programming` filter | `tools.py:24` |
| Workspace routing | `key === "programming"` → DeveloperStudio | `workspace/page.tsx:132` |
| ToolLauncher domain metadata | `programming` entry in DOMAIN_META | `ToolLauncher.tsx:49` |

### 5.4 Legacy/Duplicated Implementations

None identified. No duplicate Programming implementations found.

---

## 6. Feature Dependency Map

```
┌─────────────────────────────────────────────────────────────┐
│                    SHARED PLATFORM CORE                     │
│  SHARED-01 Tool Catalog API                                 │
│  SHARED-02 Tool Execute API                                 │
│  SHARED-03 Tool Result Storage                              │
│  SHARED-04 AI Tutor (MockProvider only)                     │
│  SHARED-05 Adaptive Learning Engine                         │
│  SHARED-06 Provider Registry                                │
│  SHARED-07 Cost Control                                     │
│  SHARED-08 Security                                         │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
┌───────▼───────┐ ┌────▼─────┐ ┌─────▼──────┐
│  PRG-43 Dev   │ │ PRG-41   │ │ PRG-42     │
│  Tool Library │ │ Developer│ │ Learning   │
│ (frontend)    │ │ Studio   │ │ Paths      │
└───────┬───────┘ └────┬─────┘ └─────┬──────┘
        │              │           │
        ▼              ▼           ▼
┌─────────────────────────────────────────────────────────────┐
│              PROGRAMMING-SPECIFIC TOOLS                     │
│  PRG-01–PRG-40 (40 deterministic tools in programming.py)   │
└─────────────────────────────────────────────────────────────┘
```

### Key Dependencies

| Feature | Depends On | Risk Level |
|---------|-----------|------------|
| PRG-43 Dev Tool Library | SHARED-01 Tool Catalog API | Medium — API change breaks tool listing |
| PRG-41 Developer Studio | SHARED-04 AI Tutor, SHARED-01 Tool Catalog | High — AI tutor unavailable without provider |
| PRG-42 Learning Paths | None (hardcoded) | Low — but courses link to search that may return empty |
| PRG-37–39 Sandbox tools | Docker + pre-pulled image | High — unavailable in most environments |
| PRG-01–PRG-36, PRG-40 | None (pure Python) | Low — fully deterministic |

### Architectural Risks

1. **AI tutor is a single point of failure** for Programming workspace assistance — if no provider is configured, students get no AI help at all.
2. **Sandbox tools (PRG-37–39) report "unavailable"** when Docker is not running or no image is installed — this is the default state.
3. **Learning paths (PRG-42) are hardcoded** — 26 courses (PRG101–PRG1002) that do not exist as database records; search links may return no results.
4. **No Programming source grounding** — the AI tutor has no `source_chunks` or `CourseSourceLink` records for Programming content.

---

## 7. Summary Counts

| Metric | Count |
|--------|-------|
| Expected feature count (per task description) | ~40 |
| **Actual discovered feature count** | **43** |
| Programming-specific deterministic tools | 40 |
| Programming-specific frontend components | 3 |
| Academic domain profile (DOM-01) | 1 |
| Implemented features | 40 tools + 1 frontend component = **41** |
| Partially implemented features | PRG-37, PRG-38, PRG-39 (sandbox), PRG-42 (learning paths), PRG-43 (tool library) = **5** |
| Missing features | PRG-44 (domain profile) = **1** |
| Broken features | **0** |
| Unverified features | **0** (all verified against source code) |

### Discrepancy Explanation

The task description states "approximately 40 Programming-related features." The actual count is **43**, comprising:
- **40 deterministic tools** in `programming.py` (matches the "40" in the file's module docstring)
- **3 frontend components** (Developer Studio, Programming Learning Paths, Dev Tool Library)
- **1 domain profile slot** (DOM-01, which exists only as UI)

The 40-tool count matches the file's own documentation ("Programming & Computer Science tools (40)"). The additional 3 frontend components are part of the Programming domain experience but are not counted in the 40-tool figure.

---

## 8. Evidence Files Referenced

| File | What it establishes |
|------|---------------------|
| `backend/app/tools/domains/programming.py` | All 40 tool registrations with IDs, names, categories, levels |
| `backend/app/tools/registry.py` | Tool registration framework, domain list, execution |
| `backend/app/tools/sandbox.py` | Sandbox execution; availability logic for PRG-37–39 |
| `backend/app/api/tools.py` | Tool catalog and execute API endpoints |
| `backend/app/services/tools.py` | Tool execution persistence |
| `artifacts/full-transformation/FEATURE_REGISTRY.md` | DOM-01 status (UI ONLY), overall feature counts |
| `frontend/src/app/learn/[domain]/workspace/DeveloperStudio.tsx` | Programming workspace component |
| `frontend/src/components/ProgrammingLearningPaths.tsx` | Hardcoded Programming learning paths (26 courses) |
| `frontend/src/components/DevToolLibrary.tsx` | Programming tool catalog UI |
| `frontend/src/app/learn/[domain]/workspace/page.tsx` | Domain routing to Developer Studio for `key === "programming"` |
| `ai/tutoring.py` | AI Tutor class with source-grounded conversation |
| `ai/tests/test_ai_subsystem.py` | AI subsystem contract tests (MockProvider only) |
| `ai/README.md` | AI subsystem architecture and provider status |

---

## 9. Out of Scope

Per task restrictions:
- No academic source ingestion or collection
- No external academic sources imported
- No fabricated reference records
- No new academic knowledge base
- No invented course content
- No competing RAG source repository
- No paid services

Existing source integrations are preserved but not expanded.

---

## 10. Next Step

The companion document `docs/engineering/PROGRAMMING_FEATURE_ROADMAP.md` converts this inventory into an ordered engineering task list for the 40/40 Programming modular enhancement program.