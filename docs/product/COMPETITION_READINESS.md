# AQVERA — Competition Readiness

**Status:** Competition-ready core vertical slice (Math 101 — Calculus I).
**Date:** 2026-12-10
**Branch:** `release/15-user-launch`

This document honestly distinguishes **implemented and verified**, **partial**,
and **planned** capabilities. Every product claim in the competition demo is
based on verified functionality. Nothing is presented as complete unless its
actual behavior has been tested.

---

## 1. What is demonstrable today (verified)

A judge can experience one complete academic vertical slice through AQVERA's
existing course architecture:

**Course → Lesson → Grounded AI Tutor → Practice → Assessment → Diagnosis →
Adaptive Learning → Progress Tracking.**

Verified end-to-end behaviors (backend tests passing, frontend build clean):

| Capability | Evidence | Status |
|------------|----------|--------|
| Course workspaces (create, publish, archive, delete) | `tests/test_courses.py` | Verified |
| Topic & lesson organization | `tests/test_study.py`, `tests/test_learning_journey.py` | Verified |
| Lesson content viewer | `tests/test_learning_journey.py` | Verified |
| Course progress tracking & rollup | `tests/test_learning_journey.py` | Verified |
| Lesson completion + resume (last_lesson_id) | `tests/test_learning_journey.py` | Verified |
| Multiple-choice / true/false / short-answer quizzes | `tests/test_study.py` | Verified |
| Objective grading (correct/incorrect + points) | `tests/test_study.py` | Verified |
| Topic mastery from actual assessment evidence | `tests/test_study.py` | Verified |
| Deterministic spaced repetition (flashcards) | `tests/test_study.py` | Verified |
| Adaptive teaching loop (standard mode, start/answer/diagnose) | `tests/test_onboarding_adaptive.py` | Verified |
| Adaptive answer correctness (correct/incorrect paths) | `tests/test_onboarding_adaptive.py` | Verified |
| Mode persisted in session_data | `tests/test_onboarding_adaptive.py` | Verified |
| Next-best-action recommendations (mastery-grounded) | `tests/test_student_intelligence.py` | Verified |
| AI tutor source-grounded Q&A (deterministic, audit, citations) | `ai/tests/test_ai_subsystem.py` | Partially verified |
| AI tutor unavailable → HTTP 503 (never mock-as-real) | `backend/app/api/tutor.py` | Verified |
| Frontend typecheck (`tsc --noEmit`) | Clean | Verified |
| Frontend production build (`next build`) | 19 routes | Verified |
| RTL (Arabic) + LTR (English) | `src/lib/translations.ts`, `LangDirection.tsx` | Implemented |
| Responsive (mobile drawer, breakpoints) | Tailwind throughout | Implemented |
| Loading / empty / error / success states | Progress, lesson, assessment pages | Implemented |

**Test results (most recent run):**
- Backend: 482 passed, 2 failed. The 2 failures are pre-existing environmental
  material-processing failures (TestClient + daemon worker timing), present
  before this sprint; not regressions.
- Frontend: TypeScript clean; production build compiles all 19 routes.

---

## 2. Math 101 vertical slice content (platform-authored)

Created via `backend/scripts/seed_math_101.py` into an isolated demo database
(`backend/demo/demo.db`). No real user data, no external citations claimed.

- Course: Math 101 — Calculus I (MATH101, published)
- 2 modules: Limits and Continuity; Derivatives
- 5 topics, 9 lessons with explanations, worked examples, exercises
- 3 assessments (15 deterministic questions) linked to topics for mastery
- All content clearly identified as platform-authored demonstration material

---

## 3. Partial capabilities (implemented in code, UI wiring in progress)

| Capability | Gap | Demo impact |
|------------|-----|-------------|
| AI tutor live answers | No provider key configured; returns 503 honestly | Demo shows the honest unavailable state OR cited answers if a judge configures a provider |
| Citations rendered | UI renders citations; live cited answers need provider + sources | Shown when available; honest state otherwise |
| Timed-exam frontend timer | Backend supports `time_limit_minutes`; frontend timer not built | Demo uses untimed quizzes |
| Assessment review UI | Grading exists in backend; dedicated review UI partial | Results shown after submit |
| Course-level progress rollup | Progress page built; recommendations now wired | Fully demonstrable |

---

## 4. Not implemented (planned, honestly out of scope for this demo)

Per the feature verification matrix, the following are NOT implemented and are
not claimed in the demo:

- AI generation workflows (summarization, flashcard/quiz generation, worked
  examples generation) — no live provider
- Multimodal (image understanding, diagram generation, equation recognition)
- TTS / transcription / speech-to-text
- Semantic vector search (BM25 keyword only; no embedding provider)
- Video/audio media player, lecture transcripts
- Docker code-sandbox execution (3 of 3 tool sandboxes unavailable)
- Mock examination mode frontend, question-bank management
- Exportable progress reports, calendar-based study sessions

---

## 5. Security (verified independently)

- `aqvera.db.bak`, `aqvera.db`, `.env`, `backend/.env`, `backend/.env.backup.*`,
  `backend/.release-backup-*` are **untracked** in git (`git ls-files
  --error-unmatch` confirms).
- `.gitignore` covers `*.db`, `*.bak`, `.env*`, `backend/data/`,
  `backend/uploads/`, `backend/.release-backup-*/`.
- Local files are preserved on disk; kept out of git. No git history rewrite
  (blocked by policy). No credentials or PII printed or committed.
- Demo database is isolated (`backend/demo/demo.db`); never touches the dev
  database or real user data.

---

## 6. Known bugs & remaining competition risks

| Risk | Mitigation |
|------|------------|
| 2 backend material-processing tests fail (environmental) | Pre-existing; not regressions. Documented; does not affect the learning-journey demo. |
| No live AI provider | Demo discloses this; deterministic assessment + mastery + recommendations still complete the journey. |
| Math 101 content is platform-authored (not externally reviewed) | Clearly labeled as demonstration content; no fake academic citations. |
| Demo DB seed writes to SQLite (not PostgreSQL) | PostgreSQL readiness exists in config (`DATABASE_URL`); demo uses SQLite for reproducibility. |

---

## 7. Recommended next engineering priorities

1. Configure a zero-cost/free AI provider so the demo can show live cited
   tutor answers (still honoring the zero-cost policy).
2. Fix the 2 pre-existing material-processing test failures (worker timing in
   TestClient).
3. Add Playwright E2E coverage for the complete learning journey (currently 15
   spec files exist; journey E2E not yet added).
4. Update `docs/product/FEATURE_VERIFICATION_MATRIX.md` and the maturity
   audit, which are now stale relative to implemented lessons/progress/
   assessments.
5. Consider PostgreSQL (Supabase) migration path for production deployment
   (config already supports `postgresql://`).

---

## 8. Files changed this sprint

- `backend/scripts/seed_math_101.py` — new: isolated demo DB seeder (Math 101)
- `frontend/src/app/progress/page.tsx` — recommendations wired into progress page
- `DECISION_LOG.md` — bug fixes + security verification recorded
- `docs/demo/COMPETITION_DEMO_GUIDE.md` — new
- `docs/demo/DEMO_SCENARIO.md` — new
- `docs/product/COMPETITION_READINESS.md` — new (this file)

**Not committed, not deployed.** Per mission rules: no push, no PR, no deploy.
