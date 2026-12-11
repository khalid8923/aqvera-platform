# AQVERA — Academic Content Studio

**Status:** Implemented and verified (backend + frontend).
**Date:** 2026-12-10

The Academic Content Studio enables authorized instructors to create, organize,
verify, review, and publish high-quality learning content at scale. It is built
additively on AQVERA's existing course architecture — no existing course,
lesson, student, or assessment system was duplicated or replaced.

---

## 1. What it does

A complete authoring workflow for structured academic content:

| Capability | How it works |
|------------|--------------|
| Courses, modules, topics, lessons | Reuses existing `Course`, `Module`, `Topic`, `Lesson` models and APIs |
| Lesson versioning | New `LessonVersion` snapshots with workflow states: `draft` → `review` → `approved` → `published` → `archived`. Only one version per lesson is `published` at a time. |
| Learning objectives | Structured `LearningObjective` records (code, statement, Bloom's level, difficulty) linked to courses and lessons |
| Lesson prerequisites | `LessonPrerequisite` relationships drive curriculum consistency and adaptive recommendations |
| AI generation drafts | `ContentGenerationDraft` records — AI-generated content that remains an **editable draft** until an instructor explicitly approves and promotes it. Never auto-published. |
| Quality assurance | `ContentValidationRecord` — deterministic QA checks (objective coverage, content presence, citation integrity) persisted as audit evidence |
| Visual content | `VisualContent` — editable structured specs (diagrams, charts, concept maps, processes) linked to lessons and objectives |
| Review & approval | `ContentReview` audit trail — who approved what content and when |

---

## 2. Workflow

1. **Create** a course (existing course authoring).
2. **Structure** modules → topics → lessons (existing authoring dialogs).
3. **Draft** lesson content directly, or generate an AI-assisted draft.
4. **Validate** with deterministic QA checks.
5. **Review** — an instructor approves or rejects the draft/version.
6. **Publish** — promotes a version to `published`, mirroring content onto the `Lesson` row so students see it.
7. **Version** — previous versions are archived; history is preserved.

AI-generated content is **never published automatically**. It stays in `pending_review` until an instructor approves it, satisfying the human-in-the-loop academic review requirement.

---

## 3. Architecture

All new tables are additive to the existing schema. No existing table or column was modified.

| Table | Purpose |
|-------|---------|
| `lesson_versions` | Immutable versioned snapshots of lessons with workflow state |
| `learning_objectives` | Structured learning objectives per course/lesson |
| `lesson_prerequisites` | Prerequisite relationships between lessons |
| `content_generation_drafts` | AI-generated drafts awaiting review (zero-cost, `estimated_cost_usd=0.0`) |
| `content_validation_records` | QA validation results (deterministic checks) |
| `visual_content` | Structured visual artifacts linked to lessons/objectives |
| `content_reviews` | Review/approval audit trail |

**Backend:** `backend/app/models/content.py`, `backend/app/services/content.py`, `backend/app/api/content.py`, migration `migrations/versions/50265a751c02_add_content_studio_models.py`, router registered in `backend/app/main.py`.

**Frontend:** `frontend/src/app/content/page.tsx` (instructor content dashboard), types in `frontend/src/lib/types.ts`.

**Route prefix:** `/content` (all endpoints require authentication; course-ownership RBAC enforced in the backend).

---

## 4. Student safety

Published lesson updates do **not** silently invalidate existing student attempts, saved progress, or historical assessment results:

- Student `LessonProgress` and `AssessmentAttempt` records link to `lesson_id`, not to a specific version.
- Version history is preserved (archived versions remain queryable).
- Publishing mirrors content onto the `Lesson` row for student-facing reads, but the version audit trail stays intact.

---

## 5. Verification

Backend tests: `backend/tests/test_content_studio.py` — **14 passed** covering lesson versions, publish/archive, objectives, prerequisites, generation drafts (create/review/promote), validation, visual content, reviews, and RBAC (non-owner blocked).

Full backend suite: **496 passed, 2 failed** — the 2 failures are pre-existing environmental material-processing failures (TestClient + daemon worker timing), present before this sprint and not regressions.

Frontend: `tsc --noEmit` clean; `next build` compiles all routes including `/content`.

---

## 6. Limitations

- The instructor dashboard (`/content`) is a server-rendered page listing owned courses; granular per-lesson version management is exposed via the API and can be extended into dialogs/modals in the course workspace.
- AI generation currently uses the mock provider (`provider="mock"`, `estimated_cost_usd=0.0`) per the zero-cost policy; no live provider key is configured.
- Deterministic QA checks cover objective coverage, content presence, and citation integrity. AI-assisted review is flagged as automated assistance, not accreditation.
