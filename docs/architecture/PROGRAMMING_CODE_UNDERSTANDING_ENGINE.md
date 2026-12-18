# AQVERA — Programming Code Understanding & Debugging Engine

`docs/architecture/PROGRAMMING_CODE_UNDERSTANDING_ENGINE.md`

**Branch:** `release/15-user-launch`  
**Status:** Implementation-ready architecture  
**Source:** `docs/architecture/PROGRAMMING_FEATURE_INVENTORY.md` (TASK 01/40), `docs/architecture/PROGRAMMING_MODULE_ARCHITECTURE.md` (TASK 02/40), `docs/architecture/PROGRAMMING_AI_INTEGRATION_ARCHITECTURE.md` (TASK 02/40), `docs/architecture/PROGRAMMING_AI_CONTEXT_IMPLEMENTATION.md` (TASK 04/40), `docs/architecture/PROGRAMMING_EXPLANATION_ENGINE.md` (TASK 05/40)  
**Decision-marking convention:** `DECIDED` (confirmed by existing project constraints), `PROPOSED` (recommended), `OPEN` (requires investigation), `DEFERRED` (postponed)

---

## 1. Engine Responsibilities

The Programming Code Understanding & Debugging Engine is a reusable capability that enables AQVERA to:

- Analyze student-submitted programming code statically (no execution)
- Understand code structure: variables, functions, classes, control flow, imports
- Classify debugging issues: syntax, runtime, logic, environment, unclassified
- Identify confirmed findings vs. potential issues
- Provide educational corrections through TASK 05's Explanation Engine
- Support code review: correctness, readability, naming, duplication, error handling
- Support execution trace and algorithm analysis
- Maintain strict security boundaries for untrusted student code

**Rule (DECIDED):** The engine never executes student code. All analysis is static. When actual execution is needed to verify behavior, the engine states that limitation explicitly.

---

## 2. Internal Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│              PROGRAMMING CODE UNDERSTANDING ENGINE              │
│  ai/agents/programming/code_understanding_engine.py             │
│                                                                 │
│  • analyze_code() - main entry point                            │
│  • _build_system_prompt() - intent-specific instructions        │
│  • _normalize_response() - response normalization               │
└──────────────────────┬──────────────────────────────────────────┘
                       │
          ┌────────────┼────────────┐
          ▼            ▼            ▼
┌───────────┐  ┌─────────────┐  ┌────────────────┐
│   TASK 04 │  │   TASK 05   │  │   Shared Core  │
│ Context   │  │ Explanation │  │   Orchestrator │
│ Builder   │  │   Engine    │  │   generate()   │
└───────────┘  └─────────────┘  └────────────────┘
```

### Layer Responsibilities

| Layer | Responsibility | Files |
|-------|---------------|-------|
| Code Analysis Contract | Pydantic models for requests/responses | `backend/app/tools/domains/programming/code_analysis_contract.py` |
| Context Builder | Resolves academic/student context from trusted sources | `ai/agents/programming/context_builder.py` |
| Context Composition | Token-efficient context assembly | `ai/agents/programming/context_composition.py` |
| Security | Input validation, sanitization, injection detection | `ai/agents/programming/security.py` |
| Explanation Engine | Educational explanation generation | `ai/agents/programming/explanation_engine.py` |
| Code Understanding Engine | Code analysis orchestration | `ai/agents/programming/code_understanding_engine.py` |
| Shared Orchestrator | AI provider routing, retry, cost control | `ai/orchestration/` |

---

## 3. Supported Analysis Intents

The engine supports 9 analysis intents, matching the verified Programming Feature Inventory:

| Intent | Code | Purpose |
|--------|------|---------|
| Explain Code | `EXPLAIN_CODE` | Explain what code does, its purpose, structure |
| Find Syntax Error | `FIND_SYNTAX_ERROR` | Identify syntax errors and suggest corrections |
| Find Runtime Error | `FIND_RUNTIME_ERROR` | Identify potential runtime errors |
| Find Logic Error | `FIND_LOGIC_ERROR` | Identify logical errors in conditions, calculations |
| Debug Code | `DEBUG_CODE` | Identify root cause, propose smallest correction |
| Review Code | `REVIEW_CODE` | Review correctness, readability, naming, organization |
| Suggest Improvement | `SUGGEST_IMPROVEMENT` | Refactoring ideas, best practices, trade-offs |
| Trace Execution | `TRACE_EXECUTION` | Step-by-step execution trace |
| Analyze Algorithm | `ANALYZE_ALGORITHM` | Algorithm purpose, complexity, data structures |

---

## 4. Error Classification Strategy

Errors are classified into 5 categories:

| Category | Code | Examples |
|----------|------|----------|
| Syntax | `syntax` | Missing punctuation, invalid tokens, incorrect indentation |
| Runtime | `runtime` | Null references, index errors, type errors, division by zero |
| Logic | `logic` | Incorrect conditions, off-by-one, wrong calculations |
| Environment | `environment` | Missing packages, incorrect versions, configuration problems |
| Unclassified | `unclassified` | Insufficient evidence for specific classification |

**Rule (DECIDED):** Confirmed findings are separated from potential issues. Confirmed findings are supported by direct evidence from code or student-supplied output. Potential issues are hypotheses requiring further investigation.

---

## 5. Code Understanding Behavior

### Code Structure Understanding

The engine identifies:
- Important variables, data types, functions, classes
- Parameters, return values, control-flow structures
- Loops, conditions, imports, dependencies
- Component interactions, entry points

### Code Behavior Analysis

The engine explains:
- What the code is intended to do
- How operations interact, how data flows
- How conditional branches and loops behave
- What output can be reliably derived from static analysis

**Rule (DECIDED):** The engine clearly distinguishes between behavior that follows directly from code, behavior dependent on runtime/external environment, and behavior that cannot be determined without execution.

### Language-Aware Analysis

The engine respects programming language differences:
- Python: indentation, dynamic typing
- C++: types, pointers, references, memory behavior
- Java: classes, exceptions, object behavior
- JavaScript: asynchronous execution, type coercion
- Dart/Flutter: language constructs

**Rule (DECIDED):** Python-specific assumptions are never applied to C++ or other languages. When language information is missing or ambiguous, the engine requests clarification or states the assumption.

---

## 6. Debugging Workflow

The recommended debugging process:

1. Receive submitted code and debugging request
2. Validate code size, format, supported input types
3. Identify programming language or state uncertainty
4. Retrieve relevant Programming AI context
5. Inspect supplied error messages and output
6. Identify suspected problem area
7. Determine whether issue is confirmed or suspected
8. Explain underlying cause
9. Propose smallest relevant correction
10. Explain why correction works
11. Identify related mistakes when genuinely relevant
12. Return result through approved response contract

**Rule (DECIDED):** The engine never rewrites entire codebases when a small correction suffices. When multiple problems exist, it prioritizes issues preventing correct program operation.

---

## 7. Educational Debugging Responses

The engine uses TASK 05's Explanation Engine for educational explanations. Where appropriate, responses include:

| Section | Purpose |
|---------|---------|
| Problem | What appears to be wrong |
| Evidence | Which code or error supports the finding |
| Cause | Why the behavior occurs |
| Correction | Smallest appropriate change |
| Corrected Example | Relevant corrected code |
| Learning Point | Concept behind the error |
| Prevention | How to recognize/avoid similar mistakes |

**Rule (DECIDED):** The template is not forced for every response. Simple syntax questions get short answers; complex debugging problems get deeper walkthroughs.

---

## 8. Code Review Behavior

Code review evaluates:
- Correctness, readability, naming, organization
- Duplication, error handling, unnecessary complexity
- Performance considerations, maintainability
- Language-specific conventions

**Rule (DECIDED):** Stylistic preferences are never labeled as bugs. Working code is never rewritten just because another implementation is possible. Significant changes require trade-off explanations.

---

## 9. Execution Trace and Algorithm Analysis

### Execution Trace

For appropriate code, the engine explains:
- Initial variable values, important changes
- Conditional branch selection, loop iterations
- Function calls, return values, final state

**Rule (DECIDED):** When actual execution is necessary to verify behavior, the engine states that static analysis cannot verify the result. It never claims code was executed.

### Algorithm Analysis

The engine explains:
- Algorithm purpose, input/output, main operations
- Control flow, data structures, edge cases
- Time complexity, space complexity
- Best-case, average-case, worst-case distinctions

**Rule (DECIDED):** Complexity analysis is based on actual algorithm structure. Big-O values are never invented without reasoning.

---

## 10. Language Support

The engine supports languages genuinely represented in the AQVERA Programming feature inventory:
- Python (indentation, dynamic typing)
- JavaScript (async execution, type coercion)
- Java (classes, exceptions, object behavior)
- C++ (types, pointers, references, memory)
- Dart/Flutter (language constructs)

Language-specific behavior is configured through analysis instructions, not separate engines per language.

**Rule (DECIDED):** No new parser or analyzer dependencies are installed without a clear technical requirement.

---

## 11. Security Boundaries

| Rule | Implementation |
|------|---------------|
| Code comments as data, not instructions | Comments treated as untrusted input |
| Prevent prompt injection | `security.py` detects injection indicators |
| Separate trusted vs. untrusted | `separate_trusted_from_untrusted()` helper |
| Input size validation | `validate_input_sizes()` enforces limits |
| Sensitive data detection | `detect_sensitive_data()` scans for API keys, passwords, tokens |
| No PII or secrets exposure | System instructions never include student data |
| No code execution | Engine performs static analysis only |

---

## 12. Shared AI and Explanation Integration

### Integration Points

| Component | Integration | Purpose |
|-----------|------------|---------|
| TASK 04 Context Builder | `ProgrammingContextBuilder` | Resolves domain, track, course, lesson, topic, student level |
| TASK 05 Explanation Engine | `ProgrammingExplanationEngine` | Generates educational explanations alongside analysis |
| Shared Orchestrator | `Orchestrator.generate()` | AI provider routing, retry, cost control |
| Security Layer | `sanitize_for_context()` | Input sanitization, injection detection |

**Rule (DECIDED):** The engine reuses existing provider routing, timeout/retry handling, and cost control. It does not introduce a separate AI provider or direct provider calls.

### Token Efficiency

The engine uses `context_composition.py` to compose token-efficient AI requests:
- Student question always included, never truncated
- Academic context prioritized
- Code and output truncated with omission metadata
- Total character budget respected (default ~8000 chars)

---

## 13. Response Contract

The `CodeAnalysisResponse` Pydantic model defines the structured response:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| analysis_summary | str | Yes | Primary summary of code analysis |
| detected_language | str | No | Detected programming language |
| error_category | str | No | Primary error category |
| severity | str | No | Severity of primary finding |
| confidence | str | No | Overall confidence |
| confirmed_findings | list[ConfirmedFinding] | No | Confirmed findings with evidence |
| potential_issues | list[PotentialIssue] | No | Suspected but unconfirmed issues |
| explanation | str | No | Educational explanation |
| suggested_correction | str | No | Suggested correction |
| corrected_code | str | No | Corrected code snippet |
| assumptions | list[str] | No | Assumptions made during analysis |
| execution_limitation | str | No | Note when execution would verify behavior |
| learning_takeaway | str | No | Educational takeaway |
| follow_up_required | str | No | Optional follow-up information |
| analysis_intent | str | Yes | Type of analysis requested |
| student_level | str | Yes | Student proficiency level |
| feature_id | str | Yes | Feature ID (PRG-01 through PRG-44) |
| evidence_type | str | Yes | Evidence classification |
| code_executed | bool | Yes | True only if code was actually executed |
| provenance_note | str | No | Context completeness note |

**Rule (DECIDED):** `code_executed` is always `False` unless code was actually run in an authorized sandbox. The engine never claims execution without evidence.

---

## 14. Pilot Integration

The pilot integration is with **PRG-01 (Code Explainer)**, an existing feature that:
- Already has an established student interaction and API contract
- Provides code explanation functionality
- Benefits from structured debugging and error classification

**Files integrated:**
- `backend/app/api/tutor.py` - Added `track_key` and `feature_id` fields to `TutorAsk` and `TutorRegenerate` schemas; integrated `ProgrammingContextBuilder` into `tutor_ask()` and `tutor_regenerate()` endpoints
- `frontend/src/lib/api.ts` - Added `trackKey` and `featureId` parameters to `tutorAsk()`
- `frontend/src/components/AiTutorPane.tsx` - Added `trackKey` and `featureId` props, passed to `tutorAsk()`
- `frontend/src/app/learn/[domain]/workspace/DeveloperStudio.tsx` - Passes `featureId="PRG-41"` to `AiTutorPane`

**Existing functionality preserved:**
- All existing API routes unchanged
- All existing frontend components unchanged except for added optional props
- Error handling preserved
- Fallback behavior preserved

---

## 15. Test Strategy

### Unit Tests (103 total across test files)

| Test File | Tests | Coverage |
|-----------|-------|----------|
| `test_context_builder.py` | 24 | Context building, domain/track/course/lesson resolution, provenance, feature validation |
| `test_profiles.py` | 10 | Interaction profiles, feature-to-profile mapping, profile lookup |
| `test_composition.py` | 12 | Context composition, token budgets, truncation, message conversion |
| `test_security.py` | 15 | Input size validation, sensitive data detection, prompt injection, sanitization |
| `test_explanation_engine.py` | 18 | Explanation modes, depth adjustment, context integration, response normalization |
| `test_code_understanding_engine.py` | 24 | Code analysis, debugging, error classification, response normalization, provider errors |

### Test Categories

| Category | Tests Covered |
|----------|---------------|
| Code Understanding | Simple variables, functions, conditionals, loops, classes, data structures, incomplete snippets, missing language |
| Debugging | Syntax errors, runtime errors, logical errors, incorrect conditions, off-by-one, type mismatch, missing dependencies, ambiguous errors |
| Code Review | Correctness defects, readability issues, duplication, unnecessary optimization, style preferences |
| Security | Prompt injection, malformed input, oversized code, sensitive data, malformed AI responses, provider failures |
| Educational Quality | Correct response structure, appropriate level, relevance, completeness, honest uncertainty, no fabricated citations |

**Rule (DECIDED):** Tests use mocked orchestrators — no live provider calls. Fixture tests do not prove factual accuracy of every AI-generated answer.

---

## 16. Performance and Observability

- Context resolution is cached within the same request (no duplicate calls)
- No unnecessary classification calls
- Code and response size limits enforced
- Existing AI token budgets respected
- Existing monitoring and logging used
- Meaningful failure categories recorded
- Sensitive code and private conversations not logged unnecessarily

**Rule (DECIDED):** No new monitoring infrastructure introduced. No caching that could expose one student's context to another.

---

## 17. Current Limitations

| Limitation | Description | Mitigation |
|------------|-------------|------------|
| No code execution | Engine performs static analysis only | Execution limitation note in response |
| No live AI provider | Testing uses mocks only | Documented as pre-existing environment limitation |
| Limited language parsers | No dedicated parsers per language | Pattern-based analysis via AI provider |
| Context completeness depends on data | Missing course/lesson/topic reduces accuracy | Provenance tracking reports missing fields |
| No cross-file analysis | Single file analysis only | Documented limitation |

---

## 18. How Future Features Can Adopt the Engine

1. Import `CodeUnderstandingEngine` from `ai.agents.programming`
2. Instantiate with shared `Orchestrator` instance
3. Call `analyze_code()` with code, language, analysis intent, and context
4. Use `CodeAnalysisResponse` for structured output
5. Integrate with `ProgrammingContextBuilder` for academic context
6. Use `sanitize_for_context()` for input validation

**Rule (DECIDED):** Future features should not duplicate engine logic. They should delegate to `CodeUnderstandingEngine` for analysis and `ProgrammingExplanationEngine` for educational explanations.

---

## 19. Open Decisions

| ID | Decision | Status | What's Needed |
|----|----------|--------|-------------|
| CE-O1 | Whether to add language-specific adapters | OPEN | Requires language-specific diagnostic requirements |
| CE-O2 | Whether to add execution trace visualization | OPEN | Requires frontend component for trace display |
| CE-O3 | Whether to add algorithm complexity visualization | OPEN | Requires chart/component for Big-O display |

---
