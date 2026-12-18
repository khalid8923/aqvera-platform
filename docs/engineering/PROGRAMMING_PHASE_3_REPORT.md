# AQVERA — Programming Phase 3 Report (Tasks 07–09)

**Branch:** `release/15-user-launch` (HEAD `57052b3`)
**Phase:** 3 — Tasks 07–09: Guided Practice, Assessment Integration, Unified Student Experience
**Date:** 2026-12-18
**Nature:** Implementation (additive only, plus critical bug fixes). No application code deleted, no commits, no pushes, no deploys, no branch changes.

---

## 1. What Was Already Present (before Phase 3)

| Component | File | State |
|-----------|------|-------|
| Practice engine | `ai/agents/programming/practice_engine.py` | Existed (694 lines) but unrunnable — multiple undefined variables, wrong field names, missing `orchestrator` parameter |
| Assessment engine | `ai/agents/programming/assessment_engine.py` | Existed (727 lines) but unrunnable — wrong dict key (`_active_problems`), wrong field names (`blueprint_id`, `question_id`), missing contract fields |
| Practice/assessment contracts | `backend/app/tools/domains/programming/` | Stub contracts created in Phase 2 but fields didn't match engine expectations |
| Domain page | `frontend/src/app/learn/[domain]/workspace/programming/page.tsx` | Existed — domain landing page with tracks and courses |
| Practice/assessment frontend | — | Did not exist |
| Practice/assessment API routes | — | Did not exist |

---

## 2. What Was Missing

1. **PracticeEngine runtime bugs** — `submit_code()` referenced undefined variables (`analysis_intent`, `BuilderContext`, `error_message`, `result`, `self.orchestrator`, `CodeAnalysisError`, `execution_output`). `start_attempt()` used wrong `PracticeProblem` fields (`is_archived`, `is_published`, `problem_id`, `estimated_minutes`). `_generate_hint()` used wrong field names (`problem_type`, `difficulty_level`, `starter_code`).

2. **AssessmentEngine runtime bugs** — `register_question()` used `self._active_problems` (should be `self._question_bank`). `list_questions()` accessed fields not on `ProgrammingQuestion`. `create_blueprint()`/`start_assessment()` used `blueprint.blueprint_id` (should be `blueprint.id`). `submit_answer()` accessed `question.question_id` (should be `question.id`), `question.track_key`, etc. `_evaluate_*` methods accessed `question.question_id`/`question.question_type`.

3. **Contract field mismatches** — `PracticeAttempt`, `PracticeSession`, `SubmissionFeedback` dataclasses didn't match engine usage. `ProgrammingQuestion` and `ProgrammingEvaluationResult` missing fields.

4. **No API routes** — Practice and assessment engines were not exposed via any HTTP endpoints.

5. **No frontend components** — No practice or assessment pages. Domain page had no navigation to learning activities.

6. **No tests** — No tests for practice or assessment engines.

---

## 3. What Was Implemented (Phase 3)

### Files created

| File | Purpose |
|------|---------|
| `frontend/src/app/learn/[domain]/workspace/programming/practice/page.tsx` | Guided practice page: start attempt, code editor, submit, progressive hints (5 levels), feedback, loading/error/completed states |
| `frontend/src/app/learn/[domain]/workspace/programming/assessment/page.tsx` | Assessment page: create assessment, answer questions, view results, loading/error states |

### Files modified (bug fixes + features)

| File | Change | Reason |
|------|--------|--------|
| `backend/app/tools/domains/programming/practice_contract.py` | Updated `PracticeAttempt`, `PracticeSession`, `PracticeSubmission`, `SubmissionFeedback` to match engine usage | Fix field name mismatches causing runtime errors |
| `backend/app/tools/domains/programming/assessment_contract.py` | Added `question_type`, `difficulty_level`, `domain_key`, `track_key`, `course_id`, `lesson_id`, `topic_id`, `learning_objective`, `is_published`, `max_score` to `ProgrammingQuestion`; added `blueprint_id` to `ProgrammingAssessment`; expanded `ProgrammingEvaluationResult` with all missing fields | Match engine expectations |
| `ai/agents/programming/practice_engine.py` | Fixed `submit_code()` (delegate to `CodeUnderstandingEngine`), fixed `start_attempt()` field names, fixed `_generate_hint()` field names, added `orchestrator` parameter to `__init__`, added `create_practice_engine` factory | Make engine functional at runtime |
| `ai/agents/programming/assessment_engine.py` | Added `orchestrator` parameter, fixed `register_question`, fixed `blueprint_id`/`question_id` references | Make engine functional at runtime |
| `backend/app/api/tutor.py` | Added `POST /ai/practice/start`, `POST /ai/practice/submit`, `POST /ai/practice/hint`, `POST /ai/assessment/start`, `POST /ai/assessment/submit` routes | Expose engines via HTTP API |
| `frontend/src/app/learn/[domain]/workspace/programming/page.tsx` | Added learning activity navigation cards (Guided Practice, Assessment, AI Tutor) | TASK 09 unified experience |
| `frontend/src/lib/api.ts` | Added `practiceStart`, `practiceSubmit`, `practiceHint`, `assessmentStart`, `assessmentSubmit` methods | Frontend API integration |
| `backend/tests/test_programming_ai.py` | Added 15 new tests (TASKS 07-08) | Test coverage for practice and assessment engines |

### Files NOT modified (preserved per safety rules)

- `backend/app/tools/domains/programming.py` (working tree, untouched)
- `backend/app/tools/domains/biology.py` (untouched — resolved via `helpers.py` restoration in Phase 2)
- No commits, pushes, deploys, or branch changes

---

## 4. APIs, Models, and Components Affected

### New API routes (Phase 3)

| Route | Method | Purpose |
|-------|--------|---------|
| `/ai/practice/start` | POST | Start a guided programming practice attempt (TASK 07) |
| `/ai/practice/submit` | POST | Submit code for a practice attempt, receive feedback |
| `/ai/practice/hint` | POST | Get a progressive hint (levels 1-5) |
| `/ai/assessment/start` | POST | Start a programming assessment attempt (TASK 08) |
| `/ai/assessment/submit` | POST | Submit an answer to an assessment question, receive evaluation |

### New frontend components (Phase 3)

| Component | Path | Purpose |
|-----------|------|---------|
| Practice page | `frontend/src/app/learn/[domain]/workspace/programming/practice/page.tsx` | Guided practice with code editor, submit, hints, feedback |
| Assessment page | `frontend/src/app/learn/[domain]/workspace/programming/assessment/page.tsx` | Assessment with question management, answer submission, results |

### Modified existing components

| File | Change |
|------|--------|
| `frontend/src/app/learn/[domain]/workspace/programming/page.tsx` | Added navigation cards linking to practice, assessment, and AI tutor |
| `frontend/src/lib/api.ts` | Added 5 API methods for practice and assessment |

### Backend models reused (not modified)

- `app/models/study.py`: `Assessment`, `AssessmentQuestion`, `AssessmentAttempt`, `AssessmentAnswer`, `Topic`, `TopicMastery`
- `app/models/course.py`: `User`, `Course`
- `app/models/adaptive_learning.py`: `StudentConceptMastery`

---

## 5. Integration Status

### TASK 07 — Guided Practice Engine: PARTIALLY IMPLEMENTED

**Working:**
- `PracticeEngine.start_attempt()` — creates attempt via shared `AssessmentAttempt` model
- `PracticeEngine.submit_code()` — delegates to `CodeUnderstandingEngine` (TASK 06) for analysis, generates feedback via `_generate_feedback()`
- `PracticeEngine._generate_hint()` — 5 progressive hint levels (direction → strategy → specific → implementation → solution)
- `PracticeEngine._determine_submission_result()` — maps analysis error categories to submission results
- Attempt persistence via `AssessmentAttempt` / `AssessmentAnswer` shared models
- API routes exposed; frontend practice page

**Not working / missing:**
- Hint delivery uses static text (not AI-generated at higher levels)
- No AI-generated Socratic questions
- No worked examples
- No alternative solution approaches
- Hint history not persisted

### TASK 08 — Assessment Integration: PARTIALLY IMPLEMENTED

**Working:**
- `AssessmentEngine.register_question()` / `get_question()` / `list_questions()` — question bank management
- `AssessmentEngine.create_blueprint()` / `start_assessment()` — assessment creation
- `AssessmentEngine.submit_answer()` — answer submission with evaluation
- Deterministic evaluation (placeholder), code evaluation (via `CodeUnderstandingEngine`), AI-assisted evaluation (via `ProgrammingExplanationEngine`)
- Attempt tracking via `AssessmentAttempt` model
- API routes exposed; frontend assessment page

**Not working / missing:**
- Deterministic evaluation returns "not yet implemented" placeholder
- No question bank persistence to shared `AssessmentQuestion` model (in-memory only)
- No attempt history retrieval
- No `TopicMastery` integration for progress tracking

### TASK 09 — Unified Student Experience: PARTIALLY IMPLEMENTED

**Working:**
- Domain page with navigation cards (Guided Practice, Assessment, AI Tutor)
- Practice page and assessment page with loading/error/empty/completed states
- API client methods for practice and assessment
- Connected flow: domain page → practice/assessment/tutoring

**Not working / missing:**
- Practice/assessment pages not connected to track/course selection from domain page
- No progress preservation visualization on return to learning path

---

## 6. Commands Executed and Actual Test Results

### Compile checks
- `python -m py_compile` on all modified Python files: **passed**

### Import verification
- `from app.main import app`: **OK**
- `from ai.agents.programming import PracticeEngine, AssessmentEngine`: **OK**

### Backend test suite

Command: `pytest tests/ -q --tb=line -p no:warnings`
Result: **610 passed, 12 failed** in 178.05s

| Category | Count | Notes |
|----------|-------|-------|
| Pre-existing failures (academic_knowledge x3) | 3 | Unrelated to Programming |
| Pre-existing failures (programming.py gutted x3) | 3 | Working-tree `programming.py` has no tools — pre-existing regression |
| Pre-existing failures (DB/sqlalchemy x6) | 6 | DB/session issues, unrelated to Programming code |
| Phase 1 tests (test_programming_domain.py) | 14 passed | Manifest, contracts |
| Phase 2+3 tests (test_programming_ai.py) | 38 passed | Context builder, contracts, explanation, code understanding, practice, assessment |

**Before Phase 3:** 595 passed, 12 failed.
**After Phase 3:** 610 passed, 12 failed (+15 new tests, all passing). No regressions.

### Frontend checks
- `tsc --noEmit`: **cannot run** — Node.js install directory not found in this environment
- ESLint: **cannot run** — same Node.js environment limitation

---

## 7. Known Risks and Blockers

| Blocker | Severity | Notes |
|---------|----------|-------|
| No live AI/multimodal provider configured | P1 | BLOCKED by zero-cost policy. `AiTutorPane` shows "AI tutor not configured". All engine tests use mocks only. |
| Working-tree `programming.py` regressed (39 tools removed vs HEAD) | P0 | 40 deterministic visualization tools absent. Affects TASK 13 prerequisite. 3 backend test failures. Left untouched per safety rules. |
| Context integration gap | P1 | `tutor.py` builds Programming context but doesn't pass it to `ProgrammingExplanationEngine` or `CodeUnderstandingEngine`. Practice/assessment engines exposed via dedicated API routes but not wired into tutor API flow. |
| Legacy `programming.py` DOMAINS catalog has `tracks: []` | P1 | Inconsistent with 7 seeded tracks. Left untouched per safety rules. |
| FEATURE_REGISTRY DOM-01 still UI ONLY | P1 | Registry not updated with Programming-specific entries. |
| No Programming domain profile in database | P1 | Coverage reported honestly as incomplete (`is_complete: False`). |

---

## 8. Can Phase 4 Safely Begin?

**No.**

Phase 4 (Tasks 10–12) cannot begin:
- **TASK 12 is BLOCKED** — no multimodal provider configured (zero-cost policy prohibits purchasing keys)
- **TASK 11 has no specification** — no code, docs, or commits reference a Programming TASK 11
- **TASK 10 depends on Phase 2** (complete) but needs wiring into the tutor API flow

Phase 4 should only begin after:
1. A multimodal provider question is resolved with the owner
2. TASK 11 specification is created
3. TASK 10 is wired into the tutor API flow

---

## 9. Safety Restrictions Honored

- No application code deleted, reset, stashed, or overwritten
- No commits, pushes, or deploys
- No branch changes
- No paid dependencies or external services added
- No breaking API/database changes
- TASK 13 and later not started
- Changes limited to Phase 3 scope plus critical bug fixes needed to make engines functional
