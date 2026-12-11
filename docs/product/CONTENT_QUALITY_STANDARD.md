# AQVERA — Content Quality Standard

**Status:** Implemented (deterministic validation layer).
**Date:** 2026-12-10

This standard defines how AQVERA validates academic content quality before
publication. It is implemented as the `ContentValidationRecord` layer and the
`/content/courses/{course_id}/validations` endpoint.

---

## 1. Validation philosophy

- **Deterministic where possible.** Checks that can be verified mechanically
  (objective coverage, content presence, citation integrity) are deterministic
  and require no AI.
- **AI-assisted review is flagged.** Any AI-based review is explicitly identified
  as automated assistance — it is **not** independent academic accreditation and
  never confers "verified" status on its own.
- **Human-in-the-loop.** AI-generated content remains a draft until an
  instructor reviews and approves it. Validation results inform, but do not
  replace, instructor judgment.

---

## 2. Deterministic checks

Each validation run produces a `ContentValidationRecord` with a `passed`
flag, a `score` (0–100), per-check results, and a human-readable `findings`
summary.

| Check | What it verifies | Pass criterion |
|-------|------------------|----------------|
| Objective coverage | The lesson is linked to at least one learning objective | ≥ 1 objective linked |
| Content present | The lesson has non-empty content | Content length > 0 |
| Citation integrity | Every `[source_key]` citation resolves to a known academic source in the registry | 0 unresolved citations |

A lesson "passes" when all applicable checks pass. The score is the percentage
of checks passed.

---

## 3. Citation integrity

Citations use the `[source_key]` notation in lesson content. A citation is
valid only if the `source_key` matches an `AcademicSource` in the registry
(ingested via the existing academic source pipeline, with page-level
`SourcePage` / `SourceChunk` references where available). Unresolved citations
cause the `citation_integrity` check to fail and are listed in `findings`.

This prevents unsupported citations from being presented as verified facts.

---

## 4. Review & approval workflow

Validation records are created by an instructor (or the system) and stored with
`validated_by_user_id`. Separately, `ContentReview` records capture an
instructor's publish decision (`approved` / `rejected` / `changes_requested`)
with a note and timestamp, providing a traceable audit trail.

A lesson may only be published from an `approved` version. Draft, review, and
archived versions are not visible to students.

---

## 5. What is NOT validated (honest limitations)

- **Academic accuracy of statements.** Deterministic checks cannot verify
  whether an explanation or answer key is factually correct.
- **Pedagogical soundness.** Difficulty appropriateness and sequencing are
  instructor judgments.
- **AI-generated content truthfulness.** AI drafts are not assumed accurate;
  they require instructor review before promotion.
- **External accreditation.** AQVERA does not claim academic review or
  accreditation for any content.

---

## 6. Verification

`tests/test_content_studio.py::test_deterministic_validation` confirms a
lesson with an objective, content, and no unresolved citations passes with
score 100.
