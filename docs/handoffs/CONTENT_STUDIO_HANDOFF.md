# AQVERA — Content Studio Handoff

**Status:** Handoff ready.
**Date:** 2026-12-10

This document hands off the Academic Content Studio implementation to the
receiving engineer or team. It summarizes what was built, how it works, what
was verified, and what remains.

---

## 1. Scope of work

Built the Academic Content Studio layer on top of AQVERA's existing course,
lesson, assessment, academic-source, and AI-tutor architecture. No existing
system was duplicated or replaced.

---

## 2. Files changed / added

### Backend (new)
- `backend/app/models/content.py` — `LessonVersion`, `LearningObjective`,
  `LessonPrerequisite`, `ContentGenerationDraft`, `ContentValidationRecord`,
  `VisualContent`, `ContentReview` (+ additive back-reference on `Lesson`)
- `backend/app/schemas/content.py` — Pydantic schemas for all content models
- `backend/app/services/content.py` — business logic: versioning, publish/
  archive, objectives, prerequisites, generation drafts (create/review/promote),
  deterministic QA validation, visual content CRUD, content reviews
- `backend/app/api/content.py` — REST routes under `/content` (course-owner
  RBAC enforced in every route)

### Backend (modified)
- `backend/app/models/__init__.py` — registered content models + back-reference
- `backend/app/main.py` — registered `content.router`
- `backend/migrations/versions/50265a751c02_add_content_studio_models.py` — migration
  (stamped at head)

### Backend (new tests)
- `backend/tests/test_content_studio.py` — 14 tests, all passing

### Frontend (new)
- `frontend/src/app/content/page.tsx` — instructor content dashboard
- `frontend/src/lib/types.ts` — added Content Studio type interfaces

### Documentation (new)
- `docs/product/ACADEMIC_CONTENT_STUDIO.md`
- `docs/product/CONTENT_QUALITY_STANDARD.md`
- `docs/handoffs/CONTENT_STUDIO_HANDOFF.md` (this file)

---

## 3. Verification results

- Content Studio backend tests: **14 passed**
- Full backend suite: **496 passed, 2 failed** (2 pre-existing environmental
  material-processing failures; not regressions)
- Frontend `tsc --noEmit`: clean
- Frontend `next build`: compiles all routes including `/content`
- Alembic migration: applies cleanly, stamped at head (`50265a751c02`)

---

## 4. Key design decisions

- **Additive only.** New tables reference existing ones (`lessons`, `courses`,
  `users`, `learning_objectives`); no existing table/column altered.
- **Versioned publishing.** `LessonVersion.state` governs visibility; only one
  `published` version per lesson. Publishing archives the previous published
  version and mirrors content onto the `Lesson` row for student reads.
- **Student records preserved.** `LessonProgress` and `AssessmentAttempt` link
  to `lesson_id`, not a version, so publishing never invalidates existing
  student attempts or progress.
- **Draft-first AI.** `ContentGenerationDraft` starts `pending_review` and is
  never auto-published. `estimated_cost_usd=0.0` (zero-cost policy). Mock
  provider used; no live key configured.
- **Backend RBAC.** Every `/content` route verifies course ownership. Frontend
  button-hiding is not treated as authorization.

---

## 5. Known limitations / next steps

| Item | Detail |
|------|--------|
| Granular version management UI | The `/content` dashboard lists courses and pending drafts. Per-lesson version create/publish/archive is available via API; a dedicated in-workspace UI (dialogs/modals) can be added next. |
| Live AI provider | Mock provider only; no live key configured. Zero-cost policy preserved. |
| AI-assisted QA | Only deterministic checks implemented. AI review would be explicitly flagged as assistance, not accreditation. |
| RTL | Frontend follows the existing global LangDirection + translations pattern; content pages inherit it. |

---

## 6. How to run

Backend:
```
cd backend
.venv\Scripts\Activate.ps1
$env:DATABASE_URL="sqlite:///./aqvera.db"
python -m pytest tests/test_content_studio.py -q
python -m pytest tests/ -q
```

Frontend:
```
cd frontend
npx tsc --noEmit
npm run build
```

Demo data (isolated, for the Math 101 vertical slice):
```
$env:DATABASE_URL="sqlite:///D:/AQVERA/backend/demo/demo.db"
python scripts/seed_math_101.py
```
