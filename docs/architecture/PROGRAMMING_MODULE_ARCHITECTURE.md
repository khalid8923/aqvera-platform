# AQVERA — Programming Module Architecture

`docs/architecture/PROGRAMMING_MODULE_ARCHITECTURE.md`

**Branch:** `release/15-user-launch`  
**Status:** Architecture design only — no implementation performed  
**Source:** `docs/architecture/PROGRAMMING_FEATURE_INVENTORY.md` (TASK 01/40), `docs/engineering/PROGRAMMING_FEATURE_ROADMAP.md`  
**Decision-marking convention:** `DECIDED` (confirmed by existing project constraints), `PROPOSED` (recommended), `OPEN` (requires investigation), `DEFERRED` (postponed)

---

## 1. Module Architecture

### 1.1 Programming Module Definition

AQVERA's Programming domain (DOM-01: "Programming & Computer Science") is organized as a **logical module** within the monorepo. It owns all Programming-specific feature logic, configurations, AI behavior profiles, validation rules, and UI components. It does **not** duplicate shared AQVERA infrastructure.

The Programming module is defined by a **clear boundary**:

| Belongs to Programming Module | Remains in Shared Core |
|------------------------------|------------------------|
| 40 deterministic Programming tools | Authentication & authorization |
| Programming feature configurations | User profiles |
| Programming AI behavior profiles | AI provider connections & LLM orchestration |
| Programming domain-specific services/adapters | Generic chat infrastructure |
| Programming-related UI components | Generic RAG infrastructure |
| Programming-specific validation | Search |
| Programming feature tests | Student progress |
| Programming documentation | Enrollment |
| Programming internal integration contracts | Generic assessments |
| | Notifications |
| | Logging & monitoring |

**Rule (DECIDED):** Programming features must not directly depend on unrelated domain internals. Other domains must not directly depend on Programming internal services. Shared Core exposes reusable interfaces; Programming supplies domain-specific behavior through explicit adapters or configurations.

### 1.2 Ownership Boundaries

| Responsibility | Owner | Evidence from codebase |
|---------------|-------|----------------------|
| 40 deterministic Programming tools | Programming module | `backend/app/tools/domains/programming.py` |
| Tool registration (`register()` decorator) | Shared Core | `backend/app/tools/registry.py` |
| Tool catalog & execute API | Shared Core | `backend/app/api/tools.py` |
| Tool result persistence | Shared Core | `backend/app/services/tools.py`, `models/tool.py` |
| Programming workspace UI | Programming module | `frontend/src/app/learn/[domain]/workspace/DeveloperStudio.tsx` |
| Programming learning paths UI | Programming module | `frontend/src/components/ProgrammingLearningPaths.tsx` |
| Dev Tool Library UI | Programming module | `frontend/src/components/DevToolLibrary.tsx` |
| AI Tutor orchestration | Shared Core | `ai/tutoring.py`, `ai/orchestration/` |
| AI provider adapters | Shared Core | `ai/providers/` |
| Adaptive learning engine | Shared Core | `ai/adaptive_learning.py` |
| Domain manifest (DOMAIN constant) | Programming module | `programming.py:38` `DOMAIN = "programming"` |

---

## 2. Physical Directory Architecture

### 2.1 Design Constraints (DECIDED)

- Backend code lives under `backend/` (Python package structure enforced by existing imports).
- Frontend code lives under `frontend/src/` (Next.js App Router enforced by existing routes).
- **Backend and frontend cannot be physically co-located** in a single directory because existing build tooling and import paths are separated.
- A **unified logical module** is defined with explicit corresponding locations and contracts.

### 2.2 Proposed Directory Tree

```
backend/
└── app/
    └── tools/
        └── domains/
            ├── __init__.py          # Imports all domain modules (existing)
            ├── programming.py       # 40 deterministic Programming tools (existing)
            ├── programming/         # NEW: Programming module package
            │   ├── __init__.py      # Module exports
            │   ├── manifest.py      # NEW: Programming domain manifest (DOMAIN, tracks, levels)
            │   ├── config.py        # NEW: Programming feature configuration
            │   ├── validation.py    # NEW: Programming-specific validation rules
            │   ├── services.py      # NEW: Programming-domain business logic services
            │   ├── adapters.py      # NEW: Adapters to shared Core APIs
            │   ├── contracts.py     # NEW: Internal integration contracts (Pydantic models)
            │   ├── tests/           # NEW: Programming module test suite
            │   │   ├── __init__.py
            │   │   └── test_*.py
            │   └── docs/            # NEW: Programming module documentation
            │       └── README.md
            └── ai_systems.py        # (unchanged, other domain)

frontend/
└── src/
    └── app/
        └── learn/
            └── [domain]/
                └── workspace/
                    ├── DeveloperStudio.tsx   # Programming workspace (existing)
                    └── programming/          # NEW: Programming module UI components
                        ├── __components__/
                        │   ├── ProgrammingLearningPaths.tsx   # (existing, moved logically)
                        │   ├── DevToolLibrary.tsx             # (existing, moved logically)
                        │   └── ...
                        ├── __hooks__/
                        │   └── useProgrammingCatalog.ts
                        ├── __types__/
                        │   └── programming.ts
                        └── __tests__/
                            └── *.test.tsx

ai/
└── agents/
    └── programming/                 # NEW: Programming-specific AI agent profiles
        ├── __init__.py
        ├── context_builder.py       # NEW: Programming AI context builder
        ├── explanation.py           # NEW: Educational explanation engine
        ├── code_understanding.py    # NEW: Code understanding engine
        └── personalization.py       # NEW: Personalized assistance engine
```

### 2.3 Directory Responsibilities

| Directory | Responsibility |
|-----------|---------------|
| `backend/app/tools/domains/programming.py` | 40 deterministic tool registrations (existing, unchanged) |
| `backend/app/tools/domains/programming/` | Programming module package — manifest, config, validation, services, adapters, contracts |
| `programming/manifest.py` | Programming domain manifest: `DOMAIN`, tracks, levels, feature registry |
| `programming/config.py` | Feature-level configuration (enabled/disabled, difficulty defaults) |
| `programming/validation.py` | Programming-specific input validation beyond shared `ToolInputError` |
| `programming/services.py` | Domain-specific business logic orchestrating shared Core services |
| `programming/adapters.py` | Adapters translating Programming needs to shared Core API contracts |
| `programming/contracts.py` | Pydantic models for internal Programming module integration |
| `programming/tests/` | Programming module unit and integration tests |
| `frontend/src/app/learn/[domain]/workspace/programming/` | Programming-specific UI components |
| `ai/agents/programming/` | Programming-specific AI behavior: context building, explanation, code understanding, personalization |

---

## 3. Feature-to-Module Mapping

All 43 Programming features from TASK 01/40 are mapped below with ownership decisions.

### 3.1 Programming-Specific Features (owned by Programming module)

| Feature ID | Official Name | Module Location | Shared Dependencies | Testing |
|-----------|--------------|-----------------|---------------------|---------|
| PRG-01–PRG-36 | 36 deterministic Programming tools | `backend/app/tools/domains/programming.py` | Tool registry, sandbox (optional) | `programming/tests/` |
| PRG-37–PRG-39 | Sandbox code runners (Python, unittest, JS) | `backend/app/tools/domains/programming.py` | Sandbox service (`backend/app/tools/sandbox.py`) | `programming/tests/` |
| PRG-40 | Comprehensive Code Review | `backend/app/tools/domains/programming.py` | Other tool executors | `programming/tests/` |
| PRG-41 | Developer Studio workspace | `frontend/src/app/learn/[domain]/workspace/DeveloperStudio.tsx` | AI Tutor, Tool Catalog API | Frontend `__tests__/` |
| PRG-42 | Programming Learning Paths | `frontend/src/components/ProgrammingLearningPaths.tsx` | None (hardcoded data) | Frontend `__tests__/` |
| PRG-43 | Dev Tool Library | `frontend/src/components/DevToolLibrary.tsx` | Tool Catalog API | Frontend `__tests__/` |
| PRG-44 | Programming Domain Profile (MISSING) | `backend/app/tools/domains/programming/manifest.py` | Domain catalog service | `programming/tests/` |

### 3.2 Shared Core Features (NOT owned by Programming module)

| Feature ID | Official Name | Shared Core Location | Programming Uses |
|-----------|--------------|---------------------|------------------|
| SHARED-01 | Tool Catalog API | `backend/app/api/tools.py` | Lists Programming tools via `domain=programming` |
| SHARED-02 | Tool Execute API | `backend/app/tools/registry.py` | Executes Programming tools |
| SHARED-03 | Tool Result Storage | `backend/app/services/tools.py`, `models/tool.py` | Persists tool execution results |
| SHARED-04 | AI Tutor | `ai/tutoring.py`, `ai/orchestration/` | Provides AI explanations in Developer Studio |
| SHARED-05 | Adaptive Learning Engine | `ai/adaptive_learning.py` | Tracks Programming topic mastery |
| SHARED-06 | Provider Registry | `ai/providers/` | Routes AI requests to providers |
| SHARED-07 | Cost Control | `ai/cost_control.py` | Budget tracking for AI usage |
| SHARED-08 | Security | `ai/security.py` | Prompt injection defense, credential handling |

---

## 4. Shared Core Contracts

Programming module integrates with Shared Core through these existing contracts:

| Contract | Location | Programming Usage |
|----------|----------|-------------------|
| `ToolDefinition` | `backend/app/tools/types.py` | Tool registration via `register()` decorator |
| `ToolField` | `backend/app/tools/types.py` | Tool input field definitions |
| `ToolInputError` | `backend/app/tools/types.py` | Validation error signaling |
| `register()` | `backend/app/tools/registry.py` | Register Programming tools with domain/level/category |
| `tool_catalog()` | `backend/app/tools/registry.py` | List Programming tools (filtered by domain) |
| `execute_tool()` | `backend/app/tools/registry.py` | Execute a specific Programming tool |
| `sandbox_status()` | `backend/app/tools/sandbox.py` | Check Docker sandbox availability |
| `run_python()` / `run_javascript()` | `backend/app/tools/sandbox.py` | Isolated code execution for PRG-37–39 |
| `Tutor.answer()` | `ai/tutoring.py` | AI tutor conversations in Developer Studio |
| `Orchestrator.generate()` | `ai/orchestration/` | AI task generation with provider routing |

**Rule (DECIDED):** Programming module must not create duplicate implementations of these contracts. It adapts to them via `programming/adapters.py`.

---

## 5. Dependency Rules

| Rule | Description | Status |
|------|-------------|--------|
| DR-01 | Programming features depend only on Shared Core contracts, not on other domain internals | DECIDED |
| DR-02 | Other domains must not import from `programming/` internal modules | DECIDED |
| DR-03 | Circular dependencies between Programming and other domains are prohibited | DECIDED |
| DR-04 | Programming domain-specific behavior is supplied through explicit adapters (`programming/adapters.py`) | DECIDED |
| DR-05 | Each Programming feature can be tested independently without other domain setup | DECIDED |
| DR-06 | AI integration uses Shared Core orchestration, not provider-specific code | DECIDED |
| DR-07 | Programming UI components import from Shared Core UI components, not from other domain UI | DECIDED |

---

## 6. Testing Strategy

| Level | Scope | Location | Tools |
|-------|-------|----------|-------|
| Unit | Individual tool executors (PRG-01–PRG-40) | `programming/tests/test_*.py` | pytest |
| Unit | Programming module services & adapters | `programming/tests/test_*.py` | pytest |
| Integration | Tool catalog + execute API for Programming domain | `backend/tests/test_catalog.py` (extended) | pytest |
| Frontend unit | Programming UI components | `frontend/src/app/learn/[domain]/workspace/programming/__tests__/` | Playwright / React Test Renderer |
| Regression | Existing course browsing, learning paths, enrollments, progress | Existing test files | pytest |

**Rule (DECIDED):** All 40 deterministic tools must have unit tests. No feature is marked IMPLEMENTED without at least one unit test.

---

## 7. Extensibility Strategy

### 7.1 Adding a New Programming Track

1. Add track entry to `programming/manifest.py` (track ID, name, difficulty, courses).
2. Add track-specific tool categories if needed.
3. Register any new tools via `register()` decorator in `programming.py`.
4. Update frontend `ProgrammingLearningPaths.tsx` if track has learning path UI.
5. No changes to other domains required.

### 7.2 Adding a New Feature

1. Define feature contract in `programming/contracts.py`.
2. Implement feature logic in `programming/services.py` or as a registered tool in `programming.py`.
3. Add validation rules in `programming/validation.py`.
4. Write unit tests in `programming/tests/`.
5. Expose via Shared Core API if frontend access needed.

### 7.3 Reuse by Other Domains

The Programming module structure (`manifest.py`, `config.py`, `validation.py`, `services.py`, `adapters.py`, `contracts.py`) is a **template** that other academic domains can replicate without copying Programming-specific logic. Each domain gets its own `domains/<domain-name>/` package with the same structure.

---

## 8. Migration Approach

The Programming module is **additive** — no existing code is moved or modified:

| Step | Action | Risk |
|------|--------|------|
| 1 | Create `programming/` package under `domains/` | None (new directory) |
| 2 | Add `manifest.py`, `config.py`, `validation.py`, `services.py`, `adapters.py`, `contracts.py` | None (new files) |
| 3 | Add tests under `programming/tests/` | None (new files) |
| 4 | Update `__init__.py` if Programming module exports need to be imported elsewhere | Low (additive import) |
| 5 | Existing `programming.py` tool registrations remain unchanged | None |

**Rollback:** Remove the `programming/` directory and any imports referencing it.

---

## 9. Architecture Decision Records

| ADR ID | Decision | Status | Rationale |
|--------|----------|--------|-----------|
| PA-01 | Programming is a logical module, not a physically separate directory | DECIDED | Backend/frontend build tooling requires separate locations |
| PA-02 | Programming module package under `backend/app/tools/domains/programming/` | DECIDED | Follows existing domain module pattern (`__init__.py` imports all domains) |
| PA-03 | 40 tools remain in `programming.py`; new module code in `programming/` package | DECIDED | Avoids rewriting working tool implementations |
| PA-04 | Programming AI agents under `ai/agents/programming/` | DECIDED | Follows existing `ai/agents/` structure pattern |
| PA-05 | Programming frontend under `frontend/src/app/learn/[domain]/workspace/programming/` | DECIDED | Follows existing workspace component structure |
| PA-06 | No duplication of Shared Core contracts | DECIDED | Prevents parallel systems performing same responsibility |
| PA-07 | Programming module is additive; no existing code moved | DECIDED | Preserves existing functionality per safety rules |

---

## 10. Open Decisions

| ID | Decision | Status | What's Needed |
|----|----------|--------|-------------|
| PA-O1 | Whether existing `ProgrammingLearningPaths.tsx` and `DevToolLibrary.tsx` are physically moved under `programming/` directory | OPEN | Requires frontend build tooling compatibility check |
| PA-O2 | Whether `programming/manifest.py` should replace or supplement `DOMAINS` list in `registry.py` | OPEN | Requires registry.py compatibility assessment |
| PA-O3 | Whether Programming-specific AI context builder replaces or extends `Tutor.answer()` parameters | OPEN | Requires `ai/tutoring.py` interface review |

---
