# AQVERA — Programming AI Integration Architecture

`docs/architecture/PROGRAMMING_AI_INTEGRATION_ARCHITECTURE.md`

**Branch:** `release/15-user-launch`  
**Status:** Architecture design only — no implementation performed  
**Source:** `docs/architecture/PROGRAMMING_FEATURE_INVENTORY.md` (TASK 01/40), `docs/architecture/PROGRAMMING_MODULE_ARCHITECTURE.md`  
**Decision-marking convention:** `DECIDED` (confirmed by existing project constraints), `PROPOSED` (recommended), `OPEN` (requires investigation), `DEFERRED` (postponed)

---

## 1. AI Integration Architecture

### 1.1 Design Principle

Programming AI integration uses AQVERA's **existing shared AI infrastructure** with Programming-specific context and behavior. No new AI provider is created. No paid services are added. No provider keys are modified.

The AI integration layer sits between the Programming module and Shared Core AI services:

```
┌─────────────────────────────────────────────────────────────────┐
│                    PROGRAMMING MODULE                            │
│  ai/agents/programming/                                          │
│  ├── context_builder.py    # Builds Programming-specific context  │
│  ├── explanation.py        # Educational explanation engine       │
│  ├── code_understanding.py # Code understanding engine            │
│  └── personalization.py    # Personalized assistance engine       │
└──────────────────────┬──────────────────────────────────────────┘
                       │ Programming AI contracts
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                    SHARED CORE AI INFRASTRUCTURE                 │
│  ai/tutoring.py          # Tutor class (course-aware)             │
│  ai/orchestration/         # Task orchestration                   │
│  ai/routing/               # Provider routing & fallback          │
│  ai/providers/             # Provider adapters                    │
│  ai/security/              # Prompt injection defense             │
│  ai/cost_control/          &  ai/monitoring/                     │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 Integration Points

| Programming Component | Shared Core Integration | Contract |
|----------------------|------------------------|----------|
| `context_builder.py` | `Tutor.answer()` parameters | `domain_key`, `topic`, `difficulty`, `language`, `mode` |
| `explanation.py` | `Orchestrator.generate()` | `TaskType.TUTOR_EXPLANATION`, messages, temperature |
| `code_understanding.py` | `Orchestrator.generate()` | `TaskType.CODE_EXPLANATION` (if available) or `TaskType.TUTOR_EXPLANATION` |
| `personalization.py` | Adaptive Learning Engine | Mastery state, difficulty recommendations |

**Rule (DECIDED):** Programming AI components call Shared Core orchestration only. They do not instantiate provider adapters directly. They do not bypass provider routing.

---

## 2. Programming Context Contract

### 2.1 Context Fields

The Programming AI Context Builder assembles only the information relevant to the current request:

| Field | Type | Required | Source | Purpose |
|-------|------|----------|--------|---------|
| `domain_key` | `str` | Yes | Programming module manifest | Identifies "programming" domain |
| `track_key` | `str \| None` | No | User's selected track | Track-specific context |
| `course_id` | `int \| None` | No | Course enrollment/selection | Course context |
| `lesson_id` | `int \| None` | No | Current lesson | Lesson context |
| `topic` | `str \| None` | No | Current learning path step | Topic being studied |
| `learning_objective` | `str \| None` | No | Course/module objectives | What student should learn |
| `student_level` | `str` | Yes | Adaptive engine mastery state | beginner/intermediate/advanced |
| `question` | `str` | Yes | User input | The actual student question |
| `code_snippet` | `str \| None` | No | User-submitted code | Code to explain/debug/review |
| `execution_output` | `str \| None` | No | Sandbox result (if any) | Compiler/runtime output |
| `feature_id` | `str` | Yes | Programming module registry | Which feature invoked AI |
| `mode` | `str` | Yes | `explain\|step_by_step\|simplify\|examples\|socratic\|review\|problem\|misconception\|summary\|practice` | Explanation style |

**Rule (DECIDED):** Only fields actually available and relevant to the current request are included. The entire student history is never passed to every AI request. No unnecessary personal data is transmitted.

### 2.2 Context Builder Output

```python
@dataclass
class ProgrammingAIContext:
    domain_key: str
    track_key: Optional[str]
    course_id: Optional[int]
    lesson_id: Optional[int]
    topic: Optional[str]
    learning_objective: Optional[str]
    student_level: str
    question: str
    code_snippet: Optional[str]
    execution_output: Optional[str]
    feature_id: str
    mode: str
    language: str = "en"
```

---

## 3. Educational Explanation Strategy

### 3.1 Explanation Modes

The Programming AI supports the following explanation modes (consistent with `ai/tutoring.py` `mode_instructions`):

| Mode | Purpose | When to Use |
|------|---------|-------------|
| `explain` | Clear concept explanation | General concept questions |
| `step_by_step` | Numbered, easy-to-follow steps | Multi-step processes, algorithms |
| `simplify` | Simple language, avoid jargon | Beginner students, unfamiliar terms |
| `examples` | Concrete, practical examples | When student needs illustration |
| `socratic` | Guide with questions, not answers | When guided learning is better |
| `review` | Review understanding, correct errors | After student attempt |
| `problem` | Solve step by step, show work | Debugging, algorithm problems |
| `misconception` | Identify and correct misconceptions | When student has wrong understanding |
| `summary` | Concise key points | Review, recap |
| `practice` | Generate practice questions | Reinforce learning |

### 3.2 Explanation Quality Requirements

| Requirement | Description |
|-------------|-------------|
| Correctness | Explanations must be technically accurate for Programming concepts |
| Relevance | Answer must address the student's actual question |
| Clarity | Language appropriate to `student_level` |
| Appropriate depth | Beginner: high-level; Advanced: implementation details |
| Consistent terminology | Use standard Programming terminology |
| Useful examples | Code examples that compile/run (conceptually) |
| Ambiguity handling | State assumptions when question is unclear |
| Safe educational behavior | Do not reveal complete answers when guided learning is appropriate |
| Honest uncertainty | Say "I don't know" or "evidence insufficient" when appropriate |

**Rule (DECIDED):** The AI must not claim that code was executed when it was not actually executed. Sandbox execution results are clearly distinguished from AI reasoning.

**Rule (DECIDED):** When verified academic references are unavailable, the AI must not fabricate citations or claim that an explanation is grounded in sources. Academic source ingestion is explicitly reserved for a later phase.

---

## 4. Code Understanding Strategy

### 4.1 Code Handling Categories

| Category | AI Role | Not AI Role |
|----------|---------|-------------|
| Explaining code | Line-by-line explanation, purpose of each block | Claiming execution without sandbox result |
| Identifying defects | Pointing out likely bugs, syntax issues | Guaranteeing correctness without testing |
| Suggesting improvements | Refactoring ideas, best practices | Rewriting code without explanation |
| Debugging questions | Analyze error messages, suggest fixes | Executing code in API process |
| Algorithm explanations | Time/space complexity, how algorithm works | Providing production-ready implementations |
| Complexity explanations | Big-O notation, performance characteristics | Benchmarking without actual execution |

### 4.2 Code Safety Rules

1. **No execution claims without evidence:** If the AI discusses code behavior, it must distinguish between "this code would do X" (reasoning) and "this code produced X" (sandbox result).
2. **No unsafe code generation:** The AI must not suggest code that deletes files, accesses network, or performs destructive operations.
3. **Sandbox distinction:** When sandbox execution is available (Docker + image), results are clearly labeled as "executed output" vs "AI explanation".

---

## 5. Personalization Strategy

### 5.1 Student Context Usage

| Data Source | Usage | Not Used For |
|-------------|-------|--------------|
| Adaptive engine mastery state | Adjust explanation depth, detect gaps | Revealing exact mastery scores to student |
| Student question | Determine topic, mode, difficulty | Storing permanent profile without consent |
| Code snippet | Explain, debug, review | Storing code permanently |
| Feature ID | Tailor response to feature purpose | Cross-feature data leakage |

### 5.2 Adaptation Rules

- **Difficulty adjustment:** Use `student_level` from adaptive engine. Beginner = simpler terms, more examples. Advanced = implementation details, edge cases.
- **Gap detection:** When mastery evidence shows weakness in a prerequisite, mention it gently without overwhelming.
- **Prerequisite suggestions:** Connect new concepts to previously learned prerequisites when evidence exists.
- **Progressive hints:** In `socratic` mode, ask guiding questions before revealing answers.
- **Exercise recommendation:** Suggest practice problems matched to current level.

**Rule (DECIDED):** The AI must not invent mastery levels or student performance data. It uses only what the adaptive engine provides.

---

## 6. Feature-to-AI Mapping

| Feature ID | Feature Name | AI Integration | Context Fields | Mode |
|-----------|-------------|----------------|----------------|------|
| PRG-01 | Code Explainer | `explanation.py` | code_snippet, student_level, mode | explain/step_by_step |
| PRG-06 | Refactoring Advisor | `code_understanding.py` | code_snippet, student_level | review/problem |
| PRG-37 | Python Sandbox Runner | None (deterministic) | N/A | N/A |
| PRG-38 | Python Unit Test Runner | None (deterministic) | N/A | N/A |
| PRG-39 | JavaScript Sandbox Runner | None (deterministic) | N/A | N/A |
| PRG-40 | Comprehensive Code Review | `code_understanding.py` + `explanation.py` | code_snippet, execution_output, student_level | review |
| PRG-41 | Developer Studio | `context_builder.py` + `Tutor.answer()` | All context fields | All modes |

**Note:** 36 of 40 deterministic tools (PRG-01–PRG-36) do not use AI. Only PRG-40 and the Developer Studio tutor integrate with AI.

---

## 7. Shared AI Service Integration

### 7.1 Orchestration Flow

```
Programming AI Component
    │
    ▼
ai/tutoring.py Tutor.answer()
    │
    ▼
ai/orchestration.py Orchestrator.generate()
    │
    ▼
ai/routing.py Router.route()
    │
    ▼
ai/providers/*  (MockProvider, OpenAI, Anthropic, etc.)
```

### 7.2 Task Types Used

| Task Type | Used By | Purpose |
|-----------|---------|---------|
| `TaskType.TUTOR_EXPLANATION` | PRG-41 Developer Studio tutor | General explanations |
| `TaskType.CODE_EXPLANATION` (if available) | PRG-01, PRG-40 | Code-specific explanations |
| `TaskType.CHAT` | General conversation | Fallback |

**Rule (DECIDED):** Programming AI components do not instantiate provider adapters. They call `Orchestrator.generate()` which handles routing, fallback, cost control, and security.

### 7.3 Provider Failure Behavior

| Scenario | Behavior |
|----------|----------|
| No provider configured | Return honest "AI tutor not configured" message |
| Provider rate-limited | Fallback to next available provider (Shared Core handles) |
| Provider error | Return error message, do not fabricate response |
| Timeout | Return timeout error, suggest retry |
| Budget exceeded | Return budget-exceeded message |

---

## 8. Response Quality Requirements

| Requirement | Implementation |
|-------------|----------------|
| Correctness | System prompt emphasizes technical accuracy; AI must not invent facts |
| Relevance | Context includes `question` and `feature_id` to scope response |
| Clarity | `student_level` and `mode` shape language complexity |
| Technical depth | Matched to `student_level` (beginner/intermediate/advanced) |
| Consistent terminology | Standard Programming terminology (no invented terms) |
| Useful examples | Code examples included when helpful, labeled as examples |
| Ambiguity handling | State assumptions explicitly |
| Safe educational behavior | `socratic` mode avoids immediate answers; guided learning preferred |
| Honest uncertainty | `evidence_type` distinguishes source/external/inference/uncertain |

**Rule (DECIDED):** No fabricated citations. When verified academic references are unavailable, the AI states evidence is insufficient.

---

## 9. Privacy and Error-Handling Rules

### 9.1 Privacy Boundaries

| Rule | Description |
|------|-------------|
| No PII transmission | Student names, emails, IDs not sent to AI |
| Minimal context | Only fields relevant to current request |
| No permanent storage of code | Code snippets used for the request only |
| Credential handling | Shared Core `ai/security.py` manages provider credentials |

### 9.2 Error Handling

| Error Type | Response |
|------------|----------|
| TutorUnavailableError | Honest message: "AI tutor not available" |
| Provider timeout | Timeout message, suggest retry |
| Invalid input | `ToolInputError`-style message with specific guidance |
| Context incomplete | Proceed with available fields, note missing context |

### 9.3 Timeout Handling

- AI requests have a configurable timeout (Shared Core `ai/monitoring.py`).
- If timeout occurs, return error message without partial fabrication.
- Students can retry with simpler question.

---

## 10. Testing and Evaluation Strategy

### 10.1 Unit Tests

| Test Area | Location | What's Tested |
|-----------|----------|---------------|
| Context builder | `ai/agents/programming/tests/test_context.py` | Context field assembly, optional field handling |
| Explanation engine | `ai/agents/programming/tests/test_explanation.py` | Mode selection, depth adjustment |
| Code understanding | `ai/agents/programming/tests/test_code.py` | Code explanation, defect identification |
| Personalization | `ai/agents/programming/tests/test_personalization.py` | Level-based adaptation, gap detection |

### 10.2 Integration Tests

| Test | Location | What's Tested |
|------|----------|---------------|
| Tutor integration | `backend/tests/test_catalog.py` (extended) | Tutor.answer() with Programming context |
| Provider fallback | Existing `ai/tests/` | Fallback when provider unavailable |
| Sandbox + AI | `programming/tests/` | Code execution then AI explanation of result |

### 10.3 Evaluation Criteria

| Criterion | Measurement |
|-----------|-------------|
| No fabricated citations | All `[E#]` citations resolve to provided sources |
| No execution claims without code execution | Sandbox results clearly labeled |
| Appropriate difficulty | Responses match `student_level` parameter |
| Honest uncertainty | "Insufficient evidence" when sources unavailable |

---

## 11. Open Decisions

| ID | Decision | Status | What's Needed |
|----|----------|--------|-------------|
| AI-O1 | Whether `TaskType.CODE_EXPLANATION` exists or should use `TaskType.TUTOR_EXPLANATION` | OPEN | Check `ai/__init__.py` TaskType enum |
| AI-O2 | Whether context builder replaces or extends `Tutor.answer()` parameters | OPEN | Review `ai/tutoring.py` `answer()` signature |
| AI-O3 | Whether Programming AI agents are classes or functions | OPEN | Follow existing `ai/agents/` pattern |

---
