# AQVERA — Programming Feature Roadmap

`docs/engineering/PROGRAMMING_FEATURE_ROADMAP.md`

**Branch:** `release/15-user-launch`  
**Roadmap date:** 2026-12-17  
**Source:** `docs/architecture/PROGRAMMING_FEATURE_INVENTORY.md` (TASK 01/40), `docs/architecture/PROGRAMMING_MODULE_ARCHITECTURE.md` (TASK 02/40), `docs/architecture/PROGRAMMING_AI_INTEGRATION_ARCHITECTURE.md` (TASK 02/40), `docs/architecture/PROGRAMMING_AI_CONTEXT_IMPLEMENTATION.md` (TASK 04/40), `docs/architecture/PROGRAMMING_EXPLANATION_ENGINE.md` (TASK 05/40), `docs/architecture/PROGRAMMING_CODE_UNDERSTANDING_ENGINE.md` (TASK 06/40)  
**Status:** Planning document with implementation progress  
**Total features inventoried:** 43 (40 tools + 3 frontend + 1 domain profile)

---

## 1. Roadmap Summary

| Metric | Count |
|--------|-------|
| Features inventoried | 43 |
| IMPLEMENTED (working, needs tests) | 41 |
| PARTIALLY_IMPLEMENTED | 5 |
| MISSING | 1 |
| BROKEN | 0 |
| UNVERIFIED | 0 |
| USING Code Understanding Engine | 1 (PRG-01 Code Explainer) |
| USING Explanation Engine | 1 (PRG-41 Developer Studio) |

**Roadmap structure:** 7 phases. Phase 0 establishes shared dependencies and the Programming module package structure. Phase 1 fixes partially implemented features. Phase 2 adds test coverage for working tools. Phase 3 runs integration and regression tests. Phase 4 implements AI integration (context, explanation, personalization). Phase 5 implements Code Understanding & Debugging Engine. Phase 6 performs final validation.

**Architecture work vs feature work separation:** Phase 0 contains architecture decisions (module package, AI integration contracts). Phases 1–6 are feature-level work. No architecture change is mixed with unrelated feature development.

**AI note:** No live AI provider is configured. AI integration tasks are limited to wiring, contracts, and fallback behavior; no provider keys are added or purchased.

---

## 2. Phase 0 — Architecture & Foundation (Prerequisites)

These tasks must complete before any Programming feature work that depends on shared infrastructure.

| Task ID | Feature ID | Feature Name | Required Work | Owner | Dependencies | Est. Effort |
|---------|-----------|--------------|---------------|-------|--------------|-------------|
| P-00 | SHARED-01 | Tool Catalog API | Verify `GET /tools/catalog?domain=programming` returns all 40 tools with correct availability flags | Backend | None | Low |
| P-01 | SHARED-02 | Tool Execute API | Verify `POST /tools/execute` correctly dispatches to all 40 tool executors and records results | Backend | P-00 | Low |
| P-02 | SHARED-03 | Tool Result Storage | Verify `ToolResult` model persists executions with correct schema | Backend | P-01 | Low |
| P-03 | SHARED-05 | Adaptive Learning Engine | Verify Programming topic mastery reads/writes work through shared engine | Backend/AI | None | Low |
| P-04 | PRG-44 | Programming Domain Profile (DOM-01) | **MISSING** — Create domain profile with coverage status, verified sources, concepts. Distinguish catalog availability from content availability. Do not present empty domain as populated. | Backend + Frontend | P-03 | Medium |
| P-05 | PA-02 | Programming Module Package | Create `backend/app/tools/domains/programming/` package with `__init__.py`, `manifest.py`, `config.py`, `validation.py`, `services.py`, `adapters.py`, `contracts.py` | Backend | P-04 | Medium |
| P-06 | PA-04 | Programming AI Agent Package | Create `ai/agents/programming/` package with `__init__.py`, `context_builder.py`, `explanation.py`, `code_understanding.py`, `personalization.py` | AI | P-05 | Medium |
| P-07 | PA-O1 | Frontend Module Directory | Evaluate and optionally create `frontend/src/app/learn/[domain]/workspace/programming/` component directory | Frontend | P-05 | Low |

**Phase 0 acceptance:** All 7 tasks complete. Programming module package exists with all required files. Programming AI agent package exists. Domain profile reports honest coverage (0 verified sources, 0 concepts, is_complete=false).

---

## 3. Phase 1 — Partially Implemented Features

These features exist but have important gaps. Fix gaps without rewriting working code.

| Task ID | Feature ID | Feature Name | Required Work | Owner | Dependencies | Est. Effort |
|---------|-----------|--------------|---------------|-------|--------------|-------------|
| P-05 | PRG-37 | Python Sandbox Runner | Add graceful unavailable UX when Docker absent. Document prerequisite (Docker + pre-pulled image). Do not pull images automatically. | Backend + Frontend | P-01 | Medium |
| P-06 | PRG-38 | Python Unit Test Runner | Same as P-05 for unittest execution path | Backend + Frontend | P-05 | Medium |
| P-07 | PRG-39 | JavaScript Sandbox Runner | Same as P-05 for Node.js execution path | Backend + Frontend | P-05 | Medium |
| P-08 | PRG-42 | Programming Learning Paths | Replace hardcoded course data with backend-driven course catalog. Remove claim "All courses are published and ready for enrollment" until backend confirms. Connect search links to actual course records. | Frontend + Backend | P-04 | Medium |
| P-09 | PRG-43 | Dev Tool Library | Connect "Open" buttons to tool execution dialogs. Remove "tool execution not connected" footer once execution is wired. | Frontend | P-01, P-02 | Medium |

**Phase 1 acceptance:** Sandbox tools report unavailable honestly; learning paths backed by real courses; tool library execution connected.

---

## 4. Phase 2 — Test Coverage for Working Tools

All 40 deterministic tools (PRG-01–PRG-36, PRG-40) are IMPLEMENTED but have **zero dedicated tests**. Add unit tests for each tool's executor function.

| Task ID | Feature IDs | Feature Names | Required Work | Owner | Dependencies | Est. Effort |
|---------|------------|---------------|---------------|-------|--------------|-------------|
| P-10 | PRG-01 | Code Explainer | Unit test: AST parsing of functions, classes, imports, loops, branches | Backend | P-01 | Low |
| P-11 | PRG-02 | Syntax Checker | Unit test: valid/invalid Python, JSON, JavaScript | Backend | P-01 | Low |
| P-12 | PRG-03 | Static Analyzer | Unit test: unused imports, bare except, mutable defaults, eval/exec detection | Backend | P-01 | Low |
| P-13 | PRG-04 | Code Metrics | Unit test: line counts, comment ratio, cyclomatic estimate | Backend | P-01 | Low |
| P-14 | PRG-05 | Complexity Estimator | Unit test: loop nesting, recursion detection, O-notation heuristics | Backend | P-01 | Low |
| P-15 | PRG-06 | Refactoring Advisor | Unit test: function length, nesting, unused imports, docstring suggestions | Backend | P-01 | Low |
| P-16 | PRG-07 | Pytest Skeleton Generator | Unit test: skeleton generation for public functions, error on no functions | Backend | P-01 | Low |
| P-17 | PRG-08 | Style Linter | Unit test: line length, tabs, trailing whitespace, naming conventions | Backend | P-01 | Low |
| P-18 | PRG-09 | Import Analyzer | Unit test: stdlib/third-party/local classification, unused import flagging | Backend | P-01 | Low |
| P-19 | PRG-10 | Signature Extractor | Unit test: function/class signature, defaults, return annotations, docstrings | Backend | P-01 | Low |
| P-20 | PRG-11 | JSON Inspector | Unit test: valid/invalid JSON, structure stats, max depth | Backend | P-01 | Low |
| P-21 | PRG-12 | Regex Tester | Unit test: match/groups/replacement, invalid pattern error | Backend | P-01 | Low |
| P-22 | PRG-13 | SQL Playground | Unit test: read-only enforcement, write keyword rejection, result formatting | Backend | P-01 | Low |
| P-23 | PRG-14 | HTML Auditor | Unit test: tag balance, alt text, heading order, accessibility | Backend | P-01 | Low |
| P-24 | PRG-15 | CSS Analyzer | Unit test: rule count, duplicate selectors, !important, empty rules | Backend | P-01 | Low |
| P-25 | PRG-16 | JavaScript Static Check | Unit test: delimiter balance, var usage, loose equality, eval detection | Backend | P-01 | Low |
| P-26 | PRG-17 | Diff Viewer | Unit test: add/removed line statistics, unified diff output | Backend | P-01 | Low |
| P-27 | PRG-18 | Base Converter | Unit test: base 2–36 conversion, invalid digit error | Backend | P-01 | Low |
| P-28 | PRG-19 | Bitwise Calculator | Unit test: AND/OR/XOR/shift, binary/hex display | Backend | P-01 | Low |
| P-29 | PRG-20 | Unicode Inspector | Unit test: character inspection, code point lookup, UTF-8 bytes | Backend | P-01 | Low |
| P-30 | PRG-21 | Sorting Visualizer | Unit test: all 5 algorithms, step recording, visualization data | Backend | P-01 | Low |
| P-31 | PRG-22 | BFS/DFS Visualizer | Unit test: traversal order, start node validation | Backend | P-01 | Low |
| P-32 | PRG-23 | Dijkstra | Unit test: shortest path distances, unreachable nodes, negative weight rejection | Backend | P-01 | Low |
| P-33 | PRG-24 | Binary Search Trace | Unit test: found/not found, low/mid/high trace, comparison count | Backend | P-01 | Low |
| P-34 | PRG-25 | Linked List Simulator | Unit test: insert/delete/reverse/append/prepend operations | Backend | P-01 | Low |
| P-35 | PRG-26 | Stack & Queue Simulator | Unit test: RPN evaluation, queue operations, error handling | Backend | P-01 | Low |
| P-36 | PRG-27 | Hash Table Simulator | Unit test: collision counting, load factor, bucket distribution | Backend | P-01 | Low |
| P-37 | PRG-28 | Recursion Trace | Unit test: factorial/fibonacci trace, call count, max depth | Backend | P-01 | Low |
| P-38 | PRG-29 | 0/1 Knapsack DP | Unit test: max value, selected items, DP table | Backend | P-01 | Low |
| P-39 | PRG-30 | Graph Analyzer | Unit test: degrees, components, cycles, bipartiteness | Backend | P-01 | Low |
| P-40 | PRG-31 | Python Tokenizer | Unit test: token types, values, lines, positions | Backend | P-01 | Low |
| P-41 | PRG-32 | AST Explorer | Unit test: node outline, indentation, max nodes limit | Backend | P-01 | Low |
| P-42 | PRG-33 | Dockerfile Analyzer | Unit test: unpinned images, root user, secrets, health checks | Backend | P-01 | Low |
| P-43 | PRG-34 | REST API Design Checker | Unit test: plural resources, kebab-case, unsafe GET | Backend | P-01 | Low |
| P-44 | PRG-35 | Data Structure Selector | Unit test: requirement-based recommendations | Backend | P-01 | Low |
| P-45 | PRG-36 | Algorithm Selector | Unit test: goal-based algorithm recommendations | Backend | P-01 | Low |
| P-46 | PRG-40 | Comprehensive Code Review | Unit test: grade assignment, risk score, combined issue reporting | Backend | P-01–P-45 | Low |

**Phase 2 acceptance:** All 40 deterministic tools have unit tests; test coverage >80% for `programming.py`.

---

## 5. Phase 3 — Integration & Regression Testing

| Task ID | Feature IDs | Feature Names | Required Work | Owner | Dependencies | Est. Effort |
|---------|------------|---------------|---------------|-------|--------------|-------------|
| P-47 | PRG-01–PRG-40 | All tools | Integration test: tool catalog endpoint returns all 40 tools with correct domain/level/category metadata | Backend | P-10–P-46 | Low |
| P-48 | PRG-01–PRG-40 | All tools | Integration test: tool execute endpoint dispatches correctly, records results, returns proper status | Backend | P-01–P-02, P-10–P-46 | Low |
| P-49 | PRG-41 | Developer Studio | Frontend test: component renders without error; AI Tutor pane loads; Dev Tool Library loads | Frontend | P-08 | Medium |
| P-50 | PRG-42 | Programming Learning Paths | Frontend test: paths render, course links navigate, empty state when no backend data | Frontend | P-08 | Medium |
| P-51 | PRG-43 | Dev Tool Library | Frontend test: tool list loads from API, filters work, unavailable tools show reason | Frontend | P-01 | Medium |
| P-52 | Cross-domain | All Programming | Regression test: existing course browsing, learning paths, enrollments, student progress, AI Tutor course context, Discover navigation all continue working | Full-stack | All prior | Medium |

**Phase 3 acceptance:** All integration tests pass; no regressions in existing functionality.

---

## 6. Phase 4 — AI Integration Architecture & Implementation

No live provider keys are added. These tasks implement the Programming AI integration contracts and wiring.

| Task ID | Feature ID | Feature Name | Required Work | Owner | Dependencies | Est. Effort |
|---------|-----------|--------------|---------------|-------|--------------|-------------|
| P-53 | AI-O1 | AI Context Builder | Implement `ai/agents/programming/context_builder.py` — assemble ProgrammingAIContext from domain, track, course, lesson, topic, student_level, question, code_snippet, execution_output, feature_id, mode | AI | P-06 | Medium |
| P-54 | AI-O2 | Educational Explanation Engine | Implement `ai/agents/programming/explanation.py` — explanation modes (explain/step_by_step/simplify/examples/socratic/review/problem/misconception/summary/practice), depth adjustment by student_level | AI | P-53 | Medium |
| P-55 | AI-O3 | Code Understanding Engine | Implement `ai/agents/programming/code_understanding.py` — explain code, identify defects, suggest improvements, distinguish execution claims from reasoning | AI | P-54 | Medium |
| P-56 | AI-O4 | Personalized Assistance Engine | Implement `ai/agents/programming/personalization.py` — difficulty adjustment, gap detection, prerequisite suggestions, progressive hints, exercise recommendations | AI | P-55 | Medium |
| P-57 | AI-O5 | Shared AI Service Integration | Wire Programming AI agents to `ai/tutoring.py Tutor.answer()` and `ai/orchestration.py Orchestrator.generate()` | AI + Backend | P-53–P-56 | Medium |
| P-58 | AI-O6 | Response Quality Rules | Implement quality checks: correctness, relevance, clarity, appropriate depth, honest uncertainty, no fabricated citations | AI | P-57 | Low |
| P-59 | PRG-41 | Developer Studio AI Wiring | Wire `courseId` and `lessonId` (currently `undefined`) so tutor has course/lesson context when available | Frontend + Backend | P-57 | Medium |
| P-60 | SHARED-04 | AI Tutor Fallback UI | Add fallback UI when no provider configured: honest "AI tutor not configured" message instead of silent failure | Frontend | P-59 | Low |

**Phase 4 acceptance:** Programming AI agents implement context building, explanation, code understanding, and personalization. Agents integrate with Shared Core orchestration. Developer Studio passes course/lesson context. Honest fallback when no provider.

---

## 7. Phase 5 — Final Validation

| Task ID | Feature IDs | Feature Names | Required Work | Owner | Dependencies | Est. Effort |
|---------|------------|---------------|---------------|-------|--------------|-------------|
| P-61 | All | All Programming features | Full test suite run: backend + frontend; verify 0 regressions | Full-stack | All prior | Medium |
| P-62 | All | All Programming features | Documentation update: record decisions, test results, known limitations | Docs | All prior | Low |

**Phase 5 acceptance:** All integration tests pass; no regressions in existing functionality.

---

## 8. Phase 6 — Code Understanding & Debugging Engine (TASK 06/40)

No live provider keys are added. These tasks implement the Programming Code Understanding & Debugging Engine, building on TASK 04/40 context integration and TASK 05/40 explanation engine.

| Task ID | Feature ID | Feature Name | Required Work | Owner | Dependencies | Est. Effort |
|---------|-----------|--------------|---------------|-------|--------------|-------------|
| P-63 | PRG-01 | Code Explainer | Pilot integration: wire Code Explainer to Code Understanding Engine. Pass code snippets, error messages, execution output through context builder. Receive structured CodeAnalysisResponse. | Backend + Frontend | P-53–P-60 | Medium |
| P-64 | PRG-01–PRG-40 | All tools | Regression test: existing tool behavior unaffected by code understanding engine integration. | Backend | P-63 | Low |
| P-65 | SHARED-04 | AI Tutor | Verify AI Tutor responses remain compatible with code understanding context. | Full-stack | P-59, P-63 | Low |

**Phase 6 acceptance:** Code Understanding Engine integrated with PRG-01 Code Explainer. Existing tool behavior unchanged. AI Tutor responses compatible.

---

## 9. Task Prioritization Rationale## 8. Task Prioritization Rationale

1. **Shared dependencies first (P-00–P-03):** All Programming tools route through the shared tool catalog/execute/storage layer. These must be verified before any tool-specific work.
2. **Domain profile before content (P-04):** DOM-01 is MISSING. Without a domain profile, Programming has no academic identity in the catalog. This is architecture work and must precede content-related tasks.
3. **Programming module package before AI agents (P-05–P-07):** The module package structure and AI agent package must exist before AI integration tasks can be implemented.
4. **Partially implemented before tests (P-05–P-09):** Fix gaps in existing features before adding test coverage for working tools.
5. **Tests for working tools (P-10–P-46):** 40 tools have zero tests. This is the largest single block of work but each task is independent and low-effort.
6. **Integration last (P-47–P-52):** Requires all unit tests and feature fixes to be in place.
7. **AI enhancement (P-53–P-60):** Dependent on module package and AI agent package; no live provider keys added.
8. **Final validation (P-61–P-62):** Requires all prior phases complete.

---

## 9. Features Requiring No Work

The following features are IMPLEMENTED and verified; no roadmap task is scheduled:

- PRG-01 through PRG-36 (36 deterministic tools) — working, need tests only (Phase 2)
- PRG-40 Comprehensive Code Review — working, needs tests only (Phase 2)

The following features are IMPLEMENTED but have scheduled enhancement tasks:

- PRG-41 Developer Studio — working UI component; AI wiring scheduled as P-59
- PRG-42 Programming Learning Paths — hardcoded data; backend integration scheduled as P-08
- PRG-43 Dev Tool Library — execution not connected; wiring scheduled as P-09

---

## 10. Features Explicitly Not Scheduled

The following are NOT part of this roadmap per task restrictions:

- Academic source ingestion or collection
- External academic source import
- Fabricated reference records
- New academic knowledge base
- Invented course content
- Competing RAG source repository
- Paid services or provider API keys

---

## 11. Dependency Order Summary

```
P-00..P-03  (shared deps verified)
    │
    ▼
P-04  (domain profile — architecture)
    │
    ▼
P-05  (Programming module package)
    │
    ▼
P-06  (Programming AI agent package)
    │
    ▼
P-07  (frontend module directory — optional)
    │
    ▼
P-05..P-09  (partially implemented fixes)
    │
    ▼
P-10..P-46  (unit tests for 40 tools — independent, parallelizable)
    │
    ▼
P-47..P-52  (integration + regression)
    │
    ▼
P-53..P-60  (AI integration: context, explanation, code understanding,
             personalization, shared service wiring, Developer Studio,
             fallback UI)
    │
    ▼
P-61..P-62  (final validation + docs)
```

---

## 12. Known Limitations

- Backend test suite cannot fully run due to pre-existing `sklearn` missing from `backend/requirements.txt` (breaks `conftest.py` import chain). This is a pre-existing environment limitation documented in `docs/engineering/ENGINEERING_BASELINE_AUDIT.md`.
- Sandbox tools (PRG-37–39) require Docker + pre-pulled images; unavailable in most development environments.
- No live AI provider configured; all AI tutor tasks limited to wiring/fallback only.
- Programming learning paths (PRG-42) use hardcoded course data; backend course records do not yet exist for PRG101–PRG1002.

---

## 13. Next Task

After this roadmap is reviewed, proceed to **TASK 03/40** — the first implementation task from this roadmap (recommended: P-05, Programming Module Package creation, or P-00, Tool Catalog API verification).