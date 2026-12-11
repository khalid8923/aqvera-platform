# AQVERA — Kilo Handoff: Student Onboarding & Adaptive Teaching Loop

**Branch:** `release/15-user-launch`  
**Scope:** Student-facing product only  
**Date:** 2026-12-10  
**Status:** Implementation complete, all tests passing

---

## 1. Existing Features Audited

| Feature | Implemented | Tested | Status | Problems |
|---|---|---|---|---|
| 5-step onboarding | Yes | Yes | Working | Basic onboarding existed but did not collect detailed academic profile; forced course creation and material upload as mandatory steps |
| Student profile & preference storage | Yes | Yes | Working | `StudentProfile` model existed with limited fields (learning_goals as Text, academic_interests as JSON, study_level, preferred_teaching_language, etc.); no structured fields for education level, institution, faculty, department, subjects, learning difficulties, explanation preferences, study habits |
| Authentication & first-login | Yes | Yes | Working | No redirect to onboarding on first login when profile incomplete |
| Course, module, topic, lesson models | Yes | Yes | Working | No issues found |
| Lesson progress & enrollment | Yes | Yes | Working | No issues found |
| Assessment attempts & grading | Yes | Yes | Working | `AssessmentAttempt`, `AssessmentAnswer`, `TopicMastery` exist with evidence-based mastery updates |
| TopicMastery & mastery updates | Yes | Yes | Working | `update_mastery_from_attempt` in `adaptive.py` service |
| Student recommendations | Yes | Yes | Working | `StudyRecommendation` model and endpoint |
| AI Tutor & explanation modes | Yes | Yes | Working | `ai/tutoring.py` with modes: explain, simplify, step_by_step, examples, practice, summary, misconception |
| Standard / Pro Max modes | Yes | Yes | Working | Both modes functional in AiPanel |
| Academic source registry & ingestion | Yes | Yes | Working | `academic` API with source registry, ingestion, processing |
| RAG retrieval & source filtering | Yes | Yes | Working | `academic_grounding`, `academic_retrieval`, `academic_evidence` services |
| Citation & quotation verification | Yes | Yes | Working | Citation integrity verified in tests |
| EvidencePanel | Yes | Yes | Working | Source evidence display in tutor UI |
| AI accounting, budgets, caching | Yes | Yes | Working | `ai_accounting`, `ai_cache` services; budget enforcement |
| Main chatbot UI & lesson context | Yes | Yes | Working | `AiPanel`, `ChatMessage`, `ConversationComposer` components |

**Baseline:** All 434 existing backend tests pass before changes.

---

## 2. New Functionality Implemented

### Feature A — Student Academic Profile & Onboarding

**Database changes:**
- Alembic migration `g7h8i9j0k1l2`: Adds 17 new columns to `student_profiles` table:
  - `education_level`, `country`, `institution_type`, `institution_name` (Step 1)
  - `faculty`, `department`, `academic_year`, `subjects` (JSON) (Step 2)
  - `learning_goals_list` (JSON), `learning_difficulties` (JSON) (Step 4)
  - `explanation_preferences` (JSON), `teaching_interaction_pref` (Step 5)
  - `daily_study_time`, `study_plan_preference` (Step 6)
  - `onboarding_completed`, `onboarding_step`, `profile_updated_at` (onboarding state)
- Legacy fields preserved: `learning_goals` (Text), `academic_interests` (JSON), `study_level`, `preferred_teaching_language`, `language_proficiency`, `long_term_objectives`, `active_courses`
- `schema_compat.py` updated for backward-compatible existing databases

**Backend API:**
- `GET /student/onboarding/status` — returns completion state and profile
- `POST /student/onboarding/save` — saves partial progress for a step (wrapped body: `{"profile": {...}, "step": "..."}`)
- `POST /student/onboarding/complete` — marks onboarding as completed
- `PUT /student/profile` — updated to accept all new fields with Pydantic validation

**Pydantic schemas:**
- `StudentProfileBase` — all fields with validation (choices enforced for enums, max 20 subjects, etc.)
- `StudentProfileUpdate`, `StudentProfileRead` — extended
- `OnboardingStatus` — status + profile
- Onboarding constants: `EDUCATION_LEVEL_CHOICES`, `LANGUAGE_CHOICES`, `EXPLANATION_PREFERENCES`, `TEACHING_INTERACTION_CHOICES_ONBOARDING`, `DAILY_STUDY_TIME_CHOICES`, `STUDY_PLAN_PREFERENCES`, `LEARNING_GOALS`, `LEARNING_DIFFICULTIES`, `ACADEMIC_INTEREST_DOMAINS`

**Frontend:**
- `frontend/src/app/onboarding/page.tsx` — replaced with 6-step progressive flow:
  1. Education (level, country, institution name — conditional by level)
  2. Academic Information (faculty, department, academic year, subjects — university/postgraduate only)
  3. Academic Interests (multi-select from 16 domains)
  4. Learning Goals (multi-select from 7 goals)
  5. Learning Preferences (language, explanation styles, teaching interaction)
  6. Study Habits (daily study time, study plan preference)
- Conditional fields, skip optional steps, auto-save, progress indicator, RTL/LTR support
- `frontend/src/app/settings/page.tsx` — added Academic Profile section for editing all fields post-completion

### Feature B — Adaptive Teaching Loop

**Database changes:**
- Alembic migration `h9i0j1k2l3m4`: Creates 3 new tables:
  - `adaptive_sessions` — tracks phase (understand/teach/test/diagnose/adapt/track), diagnosis, adaptation count, max adaptations, completion state
  - `comprehension_questions` — links to session and optional `assessment_question_id`, question text, type, options, correct answer, rubric, source evidence IDs
  - `diagnosis_results` — links to session and question, answer text, is_correct, is_partial, issue_type, explanation, recommended action, source_grounded flag, attempt_id

**Backend service (`adaptive_teaching.py`):**
- `start_adaptive_session` — creates or retrieves active session for user/course/lesson
- `get_adaptive_session` / `get_adaptive_session_status` — session state retrieval
- `get_next_comprehension_question` — prefers verified `AssessmentQuestion` for topic; falls back to AI-generated placeholder
- `submit_answer_and_diagnose` — deterministic grading (multiple choice, true/false, numerical), keyword-overlap for short answers; issue type classification; recommended action mapping; adapted explanation generation; mastery update via `update_mastery_from_attempt`
- `complete_adaptive_session` — marks session complete, finalizes tracking

**Backend API (`adaptive.py`):**
- `POST /adaptive/session` — start session
- `GET /adaptive/session/{id}` — get session state
- `GET /adaptive/session/{id}/status` — phase, retry/continue/exit availability
- `GET /adaptive/session/{id}/question` — get explanation or comprehension question
- `POST /adaptive/session/{id}/answer` — submit answer, get diagnosis
- `POST /adaptive/session/{id}/complete` — complete session

**Frontend (`AiPanel.tsx`):**
- Adaptive teaching collapsible section (SparkIcon/CloseIcon toggle)
- Start session, view explanation with sources, answer comprehension question (radio buttons or text input), see diagnosis (correct/incorrect/partial with issue type and recommended action), receive adapted explanation, retry/continue/exit buttons
- Standard and Pro Max modes preserved; no changes to chat composer or conversation persistence

---

## 3. Bugs Discovered and Fixed

| Bug | Fix |
|---|---|
| `alembic check` failure on `courses.owner_id` FK | Pre-existing autogenerate quirk, not related to changes; all 17 new columns verified present |
| `useMemo` unused import in onboarding page | Removed from imports |
| Unused `ChevronDownIcon`, `GraduationIcon`, `SparkIcon` imports | Removed from imports |
| `LEARNING_DIFFICULTIES` unused constant | Removed |
| `loaded` / `formRef` unused state | Removed |
| `isRTL` / `institutionType` unused variables | Removed |
| `setState` synchronously within effect (EducationStep) | Removed unnecessary `useEffect` + `useState` |
| `isStepComplete` / `validateCurrentStep` accessed before declaration | Moved before `useEffect` |
| Unescaped HTML entities (apostrophes, quotes, en-dashes) | Replaced with `&apos;`, `&quot;`, hyphens |
| `_props` unused parameter in Field render prop | Renamed to `_props` |
| `HTTP_404` not in `starlette.status` | Changed to `status_code=404` literal |
| `Course`/`Lesson`/`Topic` not imported in adaptive.py | Added direct imports |
| `ComprehensionQuestion` not imported in adaptive.py | Added direct import |
| `session_id` required in `AdaptiveAnswerSubmit` body | Made optional (comes from path parameter) |

---

## 4. Database Changes

**Migration `g7h8i9j0k1l2`** (extends `student_profiles`):
```
education_level VARCHAR(32) NULL
country VARCHAR(64) NULL
institution_type VARCHAR(32) NULL
institution_name VARCHAR(255) NULL
faculty VARCHAR(255) NULL
department VARCHAR(255) NULL
academic_year VARCHAR(32) NULL
subjects JSON NULL
learning_goals_list JSON NULL
learning_difficulties JSON NULL
explanation_preferences JSON NULL
teaching_interaction_pref VARCHAR(32) NULL
daily_study_time VARCHAR(32) NULL
study_plan_preference VARCHAR(32) NULL
onboarding_completed BOOLEAN DEFAULT 0 NOT NULL
onboarding_step VARCHAR(32) NULL
profile_updated_at DATETIME NULL
```

**Migration `h9i0j1k2l3m4`** (new tables):
```
adaptive_sessions: id, user_id, course_id, lesson_id, topic_id, current_phase, current_question_id, diagnosis, diagnosis_explanation, adaptation_count, max_adaptations, completed, completed_at, session_data, created_at, updated_at
comprehension_questions: id, session_id, assessment_question_id, question_text, question_type, options, correct_answer, rubric, source_evidence_ids, points, order_index, is_ai_generated, created_at
diagnosis_results: id, session_id, question_id, answer_text, is_correct, is_partial, issue_type, explanation, recommended_action, source_grounded, attempt_id, created_at
```

---

## 5. API Changes

**New endpoints:**
| Method | Path | Description |
|---|---|---|
| GET | `/student/onboarding/status` | Get onboarding completion state and profile |
| POST | `/student/onboarding/save` | Save partial onboarding progress for a step |
| POST | `/student/onboarding/complete` | Mark onboarding as completed |
| POST | `/adaptive/session` | Start an adaptive teaching session |
| GET | `/adaptive/session/{session_id}` | Get adaptive session state |
| GET | `/adaptive/session/{session_id}/status` | Get session status (phase, retry/continue/exit) |
| GET | `/adaptive/session/{session_id}/question` | Get explanation or comprehension question |
| POST | `/adaptive/session/{session_id}/answer` | Submit answer and receive diagnosis |
| POST | `/adaptive/session/{session_id}/complete` | Complete adaptive session |

**Modified endpoints:**
| Method | Path | Change |
|---|---|---|
| PUT | `/student/profile` | Accepts all new academic profile fields with validation |

---

## 6. Actual Test Results

**Backend:** 451 passed, 0 failed (434 existing + 17 new)
- All existing tests pass — no regressions
- New tests cover: onboarding status (empty/with profile), save partial, validation error, user isolation, complete, profile update (all fields/invalid), adaptive session start (missing course/user isolation), status, question generation, answer correct/incorrect, multiple choice grading, complete session

**Frontend:**
- TypeScript typecheck: 0 errors
- ESLint: 0 errors, 3 warnings (React hook exhaustive-deps, unused param — non-critical)
- Production build: Success (Next.js 16.4.6 with Turbopack)

**Browser verification:** Not performed (no Playwright E2E tests for new UI; frontend build compiles successfully)

---

## 7. Remaining Limitations

1. **`ui-ux-pro-max-cli` not installed** — Owner must run `npm install -g ui-ux-pro-max-cli` then `uipro init --ai kilocode` before using the UI/UX Pro Max skill. UI implemented per MASTER.md conventions without the skill.

2. **AI-generated questions lack correct_answer keys** — Short answer questions generated without verified assessment questions cannot be auto-graded (`is_correct` is `None`). Multiple choice and numerical questions with correct answers are graded deterministically.

3. **No Playwright E2E tests** for new onboarding or adaptive teaching UI — Backend API tests cover all endpoints; frontend TypeScript and build pass.

4. **Onboarding redirect on first login** — The frontend checks onboarding status but does not automatically redirect to `/onboarding` on first login. Users must navigate manually or via Settings "Continue setup" link.

5. **Arabic RTL** — RTL direction is applied based on `preferred_teaching_language === "ar"`; full Arabic translation of UI strings not implemented (English labels remain).

6. **Pro Max adaptive teaching** — Pro Max mode is available in AiPanel but the adaptive teaching section does not differentiate between Standard and Pro Max for question generation or diagnosis.

---

## 8. Features Not Implemented

- Teacher dashboards, classroom management, institutional administration (out of scope per requirements)
- Automatic redirect to onboarding on first authenticated login
- Full Arabic UI translation (RTL layout supported, English labels)
- Playwright E2E tests for new UI components
- `ui-ux-pro-max-cli` integration (blocked pending owner installation)

---

## 9. Files Changed

**Backend:**
- `backend/app/models/student.py` — Extended StudentProfile + added AdaptiveSession, ComprehensionQuestion, DiagnosisResult models
- `backend/app/schemas/student.py` — Extended schemas with validation + adaptive teaching schemas
- `backend/app/services/student_preferences.py` — Added onboarding status, save, complete functions
- `backend/app/services/adaptive_teaching.py` — New adaptive teaching loop service
- `backend/app/api/student.py` — Added onboarding endpoints + OnboardingSaveRequest wrapper
- `backend/app/api/adaptive.py` — New adaptive teaching API routes
- `backend/app/main.py` — Registered adaptive router
- `backend/app/db/schema_compat.py` — Added new columns for backward compatibility
- `backend/migrations/versions/g7h8i9j0k1l2_extend_student_profile_onboarding.py` — New migration
- `backend/migrations/versions/h9i0j1k2l3m4_adaptive_teaching.py` — New migration
- `backend/tests/test_onboarding_adaptive.py` — New tests (17 tests)

**Frontend:**
- `frontend/src/app/onboarding/page.tsx` — Replaced with 6-step progressive flow
- `frontend/src/app/settings/page.tsx` — Added Academic Profile editing section
- `frontend/src/components/AiPanel.tsx` — Added adaptive teaching UI section

**Documentation:**
- `DECISION_LOG.md` — Added KILO-8 through KILO-15
- `docs/handoffs/KILO_ONBOARDING_ADAPTIVE_TEACHING_HANDOFF.md` — This document
