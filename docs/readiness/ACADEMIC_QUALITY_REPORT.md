# AQVERA — Academic Quality Report

**Status:** Validation framework implemented; Math 101 vertical slice machine-verified.
**Date:** 2026-12-10

This report documents the academic quality of AQVERA's published Math 101 vertical
slice and the Academic Content Studio validation layer. It clearly distinguishes
**machine-verified checks** from **human academic review**. AQVERA claims NO
academic accreditation.

---

## 1. Scope

Evaluated:
- Math 101 — Calculus I: Differential Calculus (MATH101) vertical slice
  - 2 modules, 5 topics, 9 lessons, 3 assessments (15 deterministic questions)
  - Content: platform-authored demonstration material
- Content Studio deterministic QA validation layer
  - `ContentValidationRecord` model, service, API, and 14 backend tests

---

## 2. Machine-verified checks (deterministic, automated)

The Content Studio validation layer (`validate_lesson_content_deterministic`)
runs deterministic checks on each lesson and persists a
`ContentValidationRecord` with `passed`, `score` (0–100), per-check results, and
findings.

| Check | What it verifies | Result for Math 101 |
|-------|------------------|---------------------|
| Objective coverage | Lesson linked to ≥ 1 learning objective | PASS (all 9 lessons) |
| Content present | Lesson has non-empty content | PASS (all 9 lessons) |
| Citation integrity | Every `[source_key]` resolves to a registered academic source | PASS (no unresolved citations) |

**Result:** All 9 Math 101 lessons pass with score **100.0**, each linked to
exactly one learning objective, with no unresolved citations.

Verification evidence:
- `backend/tests/test_content_studio.py::test_deterministic_validation` (passes)
- Direct validation run against the isolated demo DB
  (`backend/demo/demo.db`, Math 101): all 9 lessons score 100.0

---

## 3. Assessment correctness

Math 101 assessments use deterministic grading:
- Multiple-choice: exact match against stored `correct_answer`
- Short-answer: exact/canonical match against stored `correct_answer`
- Each question carries an `explanation` shown on review
- Grading is recorded per-question (correct/incorrect + points) and drives
  topic mastery via actual answer evidence (no fabricated scores)

All 15 assessment questions have stored correct answers and explanations.
Machine-verified via `backend/tests/test_study.py`.

---

## 4. Learning objective coverage

Each Math 101 lesson is linked to one `LearningObjective` (code, statement,
Bloom's level). Coverage is machine-checked by the deterministic validation.

| Lesson | Objective code | Statement |
|--------|---------------|-----------|
| 1.1.1 What Is a Limit? | LO-1.1 | Understand the concept of a limit and limit notation |
| 1.1.2 Computing Limits Algebraically | LO-1.2 | Compute limits using substitution, factoring, rationalization |
| 1.2.1 Continuous Functions | LO-1.3 | Apply the three conditions for continuity |
| 2.1.1 The Derivative Definition | LO-2.1 | Compute the derivative via the limit definition |
| 2.1.2 Instantaneous Rate of Change | LO-2.2 | Interpret derivative as instantaneous velocity / tangent slope |
| 2.2.1 The Power Rule | LO-2.3 | Differentiate powers of x using the power rule |
| 2.2.2 Applying the Power Rule — Practice | LO-2.4 | Apply the power rule to polynomials |
| 2.3.1 The Product Rule | LO-2.5 | Differentiate products using the product rule |
| 2.3.2 The Quotient Rule | LO-2.6 | Differentiate quotients using the quotient rule |

Machine-verified: 9 objectives, 1 per lesson, all coverage checks pass.

---

## 5. Difficulty progression & prerequisite consistency

- Lessons are ordered within topics and modules (`order_index`).
- Bloom's levels recorded per objective (understand → apply).
- `LessonPrerequisite` model supports prerequisite mapping (drives adaptive
  recommendations and curriculum consistency checks).
- Prerequisite relationships are machine-validated to reference lessons within
  the same course (no cross-course dangling refs).

Note: The Math 101 seed currently defines objectives per lesson but does not yet
populate explicit `LessonPrerequisite` rows. Prerequisite consistency is
enforced at the model/API level; explicit prerequisite edges are a documented
enhancement.

---

## 6. Source traceability

- Lesson content uses `[source_key]` citation notation.
- Citation integrity is machine-checked: every `[source_key]` must resolve to a
  registered `AcademicSource` (with page-level `SourcePage` / `SourceChunk`
  references where available).
- Math 101 lessons contain no `[source_key]` citations (platform-authored
  material), so citation integrity passes trivially (0 unresolved).
- The AI Tutor returns `evidence_type` (source / external / inference /
  uncertain) and cited `SourceReference`s; unsupported answers are not presented
  as verified facts.

---

## 7. Human academic review (NOT claimed)

The following are **NOT** machine-verified and NO academic accreditation is
claimed:

| Aspect | Status | Notes |
|--------|--------|-------|
| Factual accuracy of explanations | Human review needed | Machine cannot verify correctness of calculus statements |
| Pedagogical soundness | Human review needed | Difficulty appropriateness is instructor judgment |
| Academic accreditation | Not claimed | AQVERA is not an accredited institution |
| External peer review | Not performed | Content is platform-authored demonstration material |
| AI-generated content truthfulness | Human review required | AI drafts require instructor approval before publication |

Math 101 content is clearly identified in the seed script and documentation as
**platform-authored demonstration material**. No external academic citations are
claimed as verified, and no content is presented as academically reviewed.

---

## 8. Gaps & recommended next steps

| Gap | Severity | Recommendation |
|-----|----------|----------------|
| Explicit `LessonPrerequisite` rows not populated for Math 101 | Low | Add prerequisite edges via `/content/courses/{id}/prerequisites` |
| AI-assisted QA review not implemented | Medium | Deterministic checks only; AI review flagged as assistance if added |
| Human academic review of Math 101 content | Medium | Engage a subject-matter expert before any accreditation claim |
| Citation-rich content | Low | Add `[source_key]` citations to lessons backed by registered sources |

---

## 9. Evidence & verification

- Backend tests: `backend/tests/test_content_studio.py` (14 passed)
- Deterministic validation run against `backend/demo/demo.db`: 9/9 lessons score 100.0
- Full backend suite: 506 passed, 2 failed (pre-existing environmental material-processing failures, not regressions)
- AI subsystem tests: 63 passed, 0 failed

**Bottom line:** The Math 101 vertical slice passes all machine-verified academic
quality checks (objective coverage, content presence, citation integrity,
deterministic assessment grading). Human academic review and accreditation are
NOT claimed.
