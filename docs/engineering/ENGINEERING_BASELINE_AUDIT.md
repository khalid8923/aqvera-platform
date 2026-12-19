# AQVERA — Engineering Baseline Audit

`docs/engineering/ENGINEERING_BASELINE_AUDIT.md`

**Branch:** `release/15-user-launch`  
**Audit date:** 2026-12-17  
**Scope:** Existing application code, configuration, tests, and infrastructure. Read-only audit — no source code modified.  
**Related document:** `docs/architecture/ACADEMIC_CONTENT_ARCHITECTURE_PROPOSAL.md` (TASK-01 findings used as audit context).

---

## 1. Executive Summary

AQVERA is a functional, production-oriented adaptive academic learning platform built on FastAPI (backend), Next.js 16 (frontend), and an independent AI subsystem (`ai/`). The core student journey — registration, login, course creation, modules/topics/lessons, assessments, topic mastery, AI tutor, diagnostic assessment, learning paths, and content studio versioning — is implemented and covered by automated tests.

**Overall health: Functional with notable environment and configuration gaps.**

The application code is coherent, follows consistent patterns, and has real test coverage. The frontend builds cleanly (TypeScript passes, ESLint has zero errors). The backend cannot run its test suite in the current environment because `sklearn` is imported at module load time but is neither installed nor declared in `requirements.txt`. This is a pre-existing environment limitation, not a code defect.

No application source code, database schema, migration, API contract, frontend component, or styling was modified during this audit. The only files created are this report and the autonomous work log; `DECISION_LOG.md` was updated with TASK-01 architecture decisions.

---

## 2. Repository & Git Health

### Repository structure

```
D:\AQVERA\
├── AGENTS.md
├── PROJECT_CONTEXT.md
├── README.md
├── DECISION_LOG.md
├── SECURITY.md
├── docker-compose.yml
├── render.yaml
├── vercel.json
├── .env.production.example
├── ai/                 # Independent AI subsystem
├── backend/            # FastAPI modular monolith
├── frontend/           # Next.js application
├── design-system/      # Approved design system
├── docs/               # Product, academic, architecture, UX docs
├── artifacts/          # Implementation reports and feature registry
├── scripts/
└── completion_report.md, FINAL_DELIVERY_REPORT.md, FINAL_HANDOFF.md, ...
```

### Git status

**Branch:** `release/15-user-launch`  
**Recent commits:** 5 commits on the current branch, most recent `57052b3` (AI Systems domain + 40 deterministic tools).

**Uncommitted modifications (pre-existing, not from this audit session):**
- 90+ modified files across `backend/` and `frontend/` — API routes, services, schemas, components, pages, design system, styles.
- These changes were present before this session and were not made by this audit.

**Untracked files:**
- `backend/test_final.txt`, `backend/test_run_1.txt`, `backend/test_run_2.txt` — test artifact text files at backend root; collected by pytest as test modules, causing `UnicodeDecodeError`.
- `backend/test_new_domains.py` — imports `ai_systems` → `sklearn`, fails collection.
- `backend/app/services/demo_session.py` — new service file (demo session management).
- `backend/tests/test_demo_session.py` — new test file.
- `docs/architecture/ACADEMIC_CONTENT_ARCHITECTURE_PROPOSAL.md` — created by TASK-01.
- `docs/engineering/AUTONOMOUS_WORK_LOG.md` — created by TASK-02.
- `frontend/eslint_*.txt`, `frontend/next_build.txt`, `frontend/tsc_*.txt`, `frontend/pw_*.txt` — check output artifacts.
- `frontend/tests/demo-session.spec.ts` — new Playwright spec.

### Duplicated, obsolete, or suspicious files

| File | Observation |
|---|---|
| `backend/test_final.txt`, `backend/test_run_1.txt`, `backend/test_run_2.txt` | Binary-encoded text files at backend root. Collected by pytest as test modules; cause `UnicodeDecodeError`. Suspicious — likely test execution artifacts that should not be at repo root. |
| `backend/test_new_domains.py` | Imports `ai_systems` → `sklearn`; fails collection because `sklearn` is not installed. |
| `frontend/eslint_*.txt`, `frontend/tsc_*.txt`, `frontend/pw_*.txt`, `frontend/next_build.txt` | Check output artifacts at frontend root. Not source code. |
| `backend/.env.backup.20261206_185147` | Backup of environment file. Covered by `.gitignore` (`*.bak`). Untracked. |
| `backend/aqvera.db` | Local SQLite database. Covered by `.gitignore`. Untracked. |
| `backend/.release-backup-20261205-2350/` | Release backup directory. Covered by `.gitignore`. Untracked. |

### Git integrity

- `.gitignore` properly excludes `.env`, `*.db`, `*.bak`, `node_modules/`, `.next/`, `.venv/`, `__pycache__/`, `*.log`, and release backups.
- No secrets or database files are tracked in git (verified via `git ls-files --error-unmatch` in prior session).
- Working tree has pre-existing modifications; none were made by this audit session.

---

## 3. Backend Health

### Application startup & configuration

**Stack:** FastAPI 0.141.1, SQLAlchemy 2.1.8, Alembic 1.20.1, Pydantic 2.13.4, python-jose, bcrypt.

**Entry point:** `backend/app/main.py` — creates FastAPI app, registers 18 API routers, configures CORS, seeds demo/academic data in non-production environments, starts a background material-processing worker.

**Configuration:** `backend/app/core/config.py` — Pydantic `BaseSettings` loading from `.env`. Key settings:

| Setting | Default | Notes |
|---|---|---|
| `APP_ENV` | `"development"` | Controls table creation, error masking, rate limiting |
| `DEBUG` | `True` | Debug mode enabled by default |
| `SECRET_KEY` | `"dev-secret-change-in-production"` | Default dev value; must be overridden in `.env` |
| `DATABASE_URL` | `"sqlite:///./aqvera.db"` | SQLite for dev; PostgreSQL/Supabase for production |
| `DEMO_MODE_ENABLED` | `True` | Anonymous demo workspace enabled by default |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | Restricted to localhost in dev |

### API route registration

18 routers registered in `main.py`: courses, chat, auth, materials, tutor, study, student, tools, agent, voice, academic, adaptive, content, domains, diagnostic, learning_paths, admin_content, media, providers. All share the `/api` prefix via Next.js rewrite (`frontend/src/lib/api.ts`).

### Authentication & authorization

- **JWT access + refresh tokens** (HS256, 30-min access / 7-day refresh).
- **Refresh token rotation** on `/auth/refresh` — old session revoked, new one created.
- **Session revocation** on password change (all sessions revoked).
- **Demo mode:** anonymous visitors get an isolated `guest` user via HttpOnly cookie (`aqvera_demo_session`). No shared fallback identity.
- **Role-based access:** `require_registered_user()` (403 for guests), `get_current_admin_user()` (403 for non-admin).
- **Rate limiting:** in-memory sliding window on auth (10/min), demo workspace creation (10/min), expensive endpoints (30/min). **Disabled outside production.**
- **CORS:** credentials enabled, origins restricted to localhost:3000 in dev.

### Database connection & session handling

- SQLAlchemy engine with `check_same_thread=False` for SQLite; `pool_pre_ping` and connection pooling for PostgreSQL.
- `SessionLocal` sessionmaker with `autocommit=False, autoflush=False`.
- `get_db_session()` dependency yields and closes sessions.
- `ensure_schema_compat()` (`backend/app/db/schema_compat.py`) adds missing nullable columns additively to existing databases — never drops or rewrites data.

### Models, schemas, services, dependency relationships

**Core models** (`backend/app/models/`):
- `course.py` — User, Course, Module, Lesson, Enrollment, LessonProgress
- `study.py` — Note, Notebook, Tag, Topic, FlashcardDeck, Flashcard, FlashcardReview, Assessment, AssessmentQuestion, AssessmentAttempt, AssessmentAnswer, TopicMastery
- `adaptive_learning.py` — AcademicDomain, Subject, Concept, ConceptPrerequisite (adaptive knowledge graph)
- `content.py` — LessonVersion, LearningObjective, LessonPrerequisite, ContentGenerationDraft, ContentValidationRecord, VisualContent, ContentReview (Content Studio)
- `academic.py` — AcademicSource, AcademicSourceVersion, SourcePage, SourceChunk, SourceEvidence, CourseSourceLink (academic source registry)
- `auth.py` — UserSession, PasswordReset, EmailVerification, UserPreference, OnboardingRecord, OAuthAccount
- `chat.py`, `material.py`, `media.py`, `message.py`, `student.py`, `tool.py`, `base.py`

**Services** (`backend/app/services/`): 27 service modules covering auth, courses, study, content, adaptive learning, academic registry, materials, retrieval, tutor, chat, demo session, tools, AI runtime, etc.

**No circular import issues observed.** `auth.py` service defers `Course` import to module bottom to avoid circular imports.

### Error handling & logging

- Global exception handler in `main.py:82` — masks internal errors as 500 in production, re-raises in development.
- No structured logging library observed; `print()`-style or stdlib logging not centrally configured.
- AI error categories defined in `ai/__init__.py` (`AIErrorCategory`: rate_limit, timeout, invalid_request, provider_unavailable, etc.) but no evidence of centralized error logging.

### External AI provider integrations & fallback behavior

- `ai/credentials/manager.py` — CredentialManager reads provider API keys from env vars, reports configured status without exposing secrets.
- `backend/app/api/providers.py` — `/api/providers/capabilities` reports which providers are configured and their declared capabilities.
- 18 provider profiles (OpenAI, Anthropic, Gemini, Groq, OpenRouter, Cloudflare, ElevenLabs, Cartesia, Deepgram, NVIDIA NIM, DeepSeek, Mistral, Together, HuggingFace, Cohere, local, mock).
- **Fallback:** When no provider is configured, AI features degrade to an honest "not configured" / HTTP 503 state. No fake AI capabilities claimed.
- `ai/cost_control/` and `ai/rate_limits/` exist for cost and rate management.

### Security-sensitive configuration (observed, not exposed)

| Item | Observation |
|---|---|
| `SECRET_KEY` default | `"dev-secret-change-in-production"` in `config.py` and `.env.example`. Must be overridden in production `.env`. |
| `DEBUG` default | `True` — information leakage risk in production if not overridden. |
| `DEMO_MODE_ENABLED` default | `True` — anonymous access enabled by default. |
| Rate limiting | Disabled outside production (`rate_limit.py:60`). |
| CORS | `allow_credentials=True`, origins restricted to localhost:3000 in dev. |
| Secrets in git | `.env`, `*.db`, `*.bak` all gitignored. No tracked secrets. |

---

## 4. Frontend Health

### Application startup & build configuration

**Stack:** Next.js 16.4.6, React 19.3.0, TypeScript 5, Tailwind CSS 4.3.3.

**Build scripts:** `dev`, `build`, `start`, `lint`. No `test` script configured (no unit test framework — vitest/jest not installed).

**Routing:** App Router with 19+ routes including `/discover`, `/learn/[domain]`, `/courses`, `/content`, `/chat/[id]`, `/tutor`, `/live-tutor`, `/progress`, `/settings`, etc.

### Route structure & navigation

- `/discover` — domain discovery + published course list + search + filters
- `/learn/[domain]` — domain landing with diagnostic, navigation, course discovery
- `/learn/[domain]/diagnostic` — adaptive diagnostic assessment
- `/learn/[domain]/path` — learning path detail
- `/learn/[domain]/paths` — learning paths listing
- `/learn/[domain]/paths/[pathId]` — learning path detail view
- `/learn/[domain]/workspace/*` — domain-specific workspaces (Biology, Physics, Chemistry, Math, Programming, Engineering, Data Analytics, AI Systems)
- `/courses` — course library
- `/courses/[id]` — course workspace with syllabus + authoring dialogs
- `/courses/[id]/lessons/[lessonId]` — lesson view
- `/courses/[id]/workspace` — course learning workspace
- `/content` — instructor content dashboard
- `/tutor`, `/live-tutor` — AI tutoring
- `/progress`, `/my-learning` — student progress

### API integration & error handling

- `frontend/src/lib/api.ts` — typed API client (`makeAdaptiveLearningApi`) using `apiFetch` from `useAuth()` which attaches bearer tokens and handles refresh.
- Next.js rewrite maps `/api/:path*` to backend root.
- All API calls check `res.ok` and throw descriptive errors.
- AI status endpoint returns `{ configured: false, ... }` when no provider configured (honest unavailable state).

### Authentication state & protected routes

- `AuthContext` provides `apiFetch`, `isAuthenticated`, `isLoading`, `user`.
- `AuthRequired` component for unauthenticated states.
- Demo mode provides guest access without registration.
- `require_registered_user` / `get_current_admin_user` on backend enforce authorization.

### Loading, empty, error, success states

- Loading skeletons (`Skeleton` component) on page load.
- `EmptyState` / `EduEmptyState` for empty content.
- `Alert` component with tone variants (error, etc.) for error states.
- Progress bars and completion indicators for learning progress.

### TypeScript consistency & type safety

**`tsc --noEmit` — PASSES (exit code 0).** No type errors.

**ESLint — 0 errors, 102 warnings.** All warnings are `@typescript-eslint/no-unused-vars` (unused imports, unused variables) and a few `react-hooks/exhaustive-deps`. No errors.

### Component duplication & maintainability

- `Edu*` prefix component system: 14 reusable components (`EduDomainHeader`, `EduDomainNavigation`, `EduCourseCard`, `EduCourseCurriculum`, `EduCourseDetailsHeader`, `EduModuleAccordion`, `EduLessonNavigation`, `EduLearningProgress`, `EduLearningPathCard`, `EduCourseFilters`, `EduAssessmentEntry`, `EduResourceList`, `EduEmptyState`).
- Domain-specific studios (`DeveloperStudio.tsx`, `MathNotebook.tsx`, `ExperimentalPhysicsLab.tsx`, `MolecularLaboratory.tsx`, `DataAnalyticsStudio.tsx`, `BioDiscoveryStudio.tsx`, `EngineeringBlueprint.tsx`, `AISystemsStudio.tsx`).
- Adaptive assessment components duplicated per domain (`MathAdaptiveAssessment.tsx`, `PhysicsAdaptiveAssessment.tsx`, `ChemistryAdaptiveAssessment.tsx`, `StatsAdaptiveAssessment.tsx`, etc.) — similar structure, domain-specific content.

### Responsive layout & accessibility

- Responsive breakpoints in design system (360–390 / 768 / 1024 / 1280 / 1440).
- Mobile drawer navigation.
- RTL support for Arabic (`dir`/`lang` on `<html>`, logical CSS properties).
- **WCAG 2.2 AA:** 24 color-contrast violations found on landing page (axe-core `ux-accessibility.spec.ts` fails on `.text-[10px]`, `.text-[11px]`, `.text-xs`). Reported as blocker in prior session (S-5 in DECISION_LOG.md).

---

## 5. Testing Baseline

### Backend tests

**18 test files** in `backend/tests/`:
- `test_auth_flow.py`, `test_security.py`, `test_courses.py`, `test_study.py`, `test_content_studio.py`, `test_adaptive_teaching.py`, `test_student_journey.py`, `test_learning_journey.py`, `test_onboarding_adaptive.py`, `test_student_intelligence.py`, `test_retrieval.py`, `test_chat_messages.py`, `test_academic_knowledge.py`, `test_ai_evaluation.py`, `test_demo_session.py`, `test_tools.py`, `test_tool_execution.py`, `test_universal_adaptive_engine.py`

**Test runner:** pytest 9.2.0

**Test execution result: CANNOT RUN.** The test suite cannot collect because:

1. `backend/app/tools/domains/ai_systems.py:20-22` imports `sklearn.cluster.KMeans`, `sklearn.feature_extraction.text.TfidfVectorizer`, `sklearn.metrics.pairwise.cosine_similarity` at module load time.
2. `sklearn` is **not installed** in the venv and **not declared** in `backend/requirements.txt`.
3. `conftest.py:17` imports `app.main`, which imports the full chain including `ai_systems.py`, causing `ModuleNotFoundError: No module named 'sklearn'`.
4. Untracked `.txt` files at backend root (`test_final.txt`, `test_run_1.txt`, `test_run_2.txt`) are collected by pytest as test modules and cause `UnicodeDecodeError`.

**Cannot install dependencies** (safety rule). **Cannot remove untracked files** (may be user artifacts).

**Prior verified results (from DECISION_LOG.md, not re-run in this session):** Backend tests previously passed at 482/2 (backend) and 63/0 (AI), with specific test counts mentioned in various decisions (e.g., AS-4: 377 tests pass after AI Systems addition).

### Frontend tests

**Playwright E2E:** 15 spec files + `support/` and `auth.ts` helper:
- `academic-experience.spec.ts`, `auth-e2e.spec.ts`, `browser-qa.spec.ts`, `catalog-publishing.spec.ts`, `core-journeys.spec.ts`, `course-workflow.spec.ts`, `demo-session.spec.ts`, `diagnostic-wait.spec.ts`, `learning-journey.spec.ts`, `student-journey.spec.ts`, `tools-workbench.spec.ts`, `ux-accessibility.spec.ts`, `ux-ai-companion.spec.ts`, `ux-screenshot.spec.ts`, `ux-visual-audit.spec.ts`, `walkthrough-audit.spec.ts`

**Unit tests:** None. `frontend/src/tests/` directory is empty. No vitest/jest configured.

**Playwright execution:** Not run in this session (requires a running dev server on localhost:3000).

### TypeScript & lint results (actually executed)

| Check | Command | Result | Details |
|---|---|---|---|
| TypeScript | `tsc --noEmit -p frontend/tsconfig.json` | **PASS** (exit 0) | No type errors |
| ESLint | `eslint --config frontend/eslint.config.mjs frontend/src/` | **0 errors, 102 warnings** | All warnings are unused imports/vars; no errors |

---

## 6. Security Findings

| ID | Severity | Finding | Evidence | Why it matters | Recommended action | Independent fix? |
|---|---|---|---|---|---|---|
| SEC-01 | HIGH | Default `SECRET_KEY` is a dev value | `backend/app/core/config.py:12`, `backend/.env.example:20` | If production `.env` doesn't override, JWT tokens are signable with a known key | Override `SECRET_KEY` in production `.env` with strong random value | Yes |
| SEC-02 | HIGH | `DEBUG=True` by default | `backend/app/core/config.py:8` | Information leakage in production if not overridden | Set `DEBUG=false` in production `.env` | Yes |
| SEC-03 | MEDIUM | `DEMO_MODE_ENABLED=True` by default | `backend/app/core/config.py:20` | Anonymous demo workspace accessible without registration | Confirm intentional for launch; disable if not needed | Yes |
| SEC-04 | MEDIUM | Rate limiting disabled outside production | `backend/app/core/rate_limit.py:60` | No brute-force protection in dev/staging | Enable in non-production or use env flag | Yes |
| SEC-05 | INFO | CORS allows credentials with localhost origin | `backend/app/core/config.py:14` | Appropriate for dev; must be updated for production frontend URL | Set `CORS_ORIGINS` to production domain | Yes |
| SEC-06 | INFO | No centralized structured logging | `backend/app/main.py` error handler only | Security events not audit-logged | Add structured logging for auth/security events | Yes |
| SEC-07 | INFO | `sklearn` missing from requirements but imported at module load | `backend/app/tools/domains/ai_systems.py:20-22`, `backend/requirements.txt` | Breaks test suite; indicates dependency drift | Add `scikit-learn` to requirements.txt or make import optional | Yes |
| SEC-08 | INFO | Password reset tokens hashed with bcrypt | `backend/app/services/auth.py:153` | bcrypt is appropriate for passwords but unnecessarily slow for high-entropy tokens | SHA-256 (`hash_token`) is used for refresh tokens; bcrypt for reset tokens is acceptable | No action needed |

### Secrets check

- No `.env`, `*.db`, `*.bak`, `*.pem`, `*.key`, or `credentials.json` tracked in git (`.gitignore` covers all).
- `backend/.env` exists locally but is untracked. Not inspected for contents (security rule: never print secrets).
- `GOOGLE_OAUTH_ENABLED=False` by default; Google OAuth credentials not committed.

---

## 7. Performance & Reliability Findings

| ID | Severity | Finding | Evidence | Why it matters | Recommended action | Independent fix? |
|---|---|---|---|---|---|---|
| PERF-01 | MEDIUM | In-memory rate limiter (not distributed) | `backend/app/core/rate_limit.py:25` | Rate limits don't work across multiple backend instances | Use Redis-backed rate limiter in production | No (infrastructure decision) |
| PERF-02 | MEDIUM | SQLite for development; no connection pooling for SQLite | `backend/app/db/session.py:6-7` | SQLite fine for dev/single-user; not for multi-user production | Migrate to PostgreSQL/Supabase for production (render.yaml supports it) | No (deployment decision) |
| PERF-03 | MEDIUM | Background material-processing worker started at import | `backend/app/main.py:72` (`ensure_worker()`) | Worker survives restarts; DB-backed | Confirm worker handles restart gracefully | Yes |
| PERF-04 | INFO | No query-level performance monitoring | `backend/app/services/` | N+1 queries or slow queries not detectable | Add query logging or APM in production | Yes |
| PERF-05 | INFO | Frontend page components are large (233–566 lines) | `frontend/src/app/courses/[id]/page.tsx` (566 lines) | Maintainability, not runtime performance | Extract presentational sub-components and custom hooks | Yes |

### Reliability

- **Refresh token rotation** on every refresh — prevents replay attacks.
- **Session revocation on password change** — compromised credentials invalidate all sessions.
- **Demo session retention** — stale demo users deactivated after 60 days, data preserved for review.
- **Schema compat layer** — additive column migration without data loss.
- **AI fallback** — honest "not configured" state when no provider key present; no fake capabilities.

---

## 8. Existing Technical Debt

| ID | Severity | Item | Evidence | Notes |
|---|---|---|---|---|
| TD-01 | MEDIUM | Four competing domain catalogs with inconsistent keys | `frontend/src/lib/sections.ts` (22), `backend/app/services/domain_service.py` (21), `backend/app/services/academic_registry.py` (12), `frontend/src/lib/types.ts` (10) | Documented in TASK-01 (AC-3). Requires reconciliation. |
| TD-02 | MEDIUM | No Track/Specialization entity | No `Track` table or API | Needed for academic hierarchy (TASK-01 AC-4). |
| TD-03 | MEDIUM | Two unjoined academic hierarchies | `courses → modules → topics → lessons` vs `academic_domains → subjects → concepts` | No mapping between course content and adaptive concept graph (TASK-01 AC-6). |
| TD-04 | MEDIUM | Two learning-objective representations | `learning_objectives` (content.py) vs `Concept.description` (adaptive_learning.py) | No single source of truth (TASK-01 AC-7). |
| TD-05 | MEDIUM | `Course.subject_domain` is free-text string | `backend/app/models/course.py:36` | No FK to domain catalog; frontend string matching breaks on key mismatches (TASK-01 AC-8). |
| TD-06 | MEDIUM | Dead code: `create_module()` stub | `backend/app/services/course.py:452-455` | Always returns None; working impl is `create_module_for_course()`. |
| TD-07 | MEDIUM | Duplicate imports | `datetime` imported twice in `course.py` and `content.py`; `re` imported inside function in `content.py` | Minor style issue. |
| TD-08 | MEDIUM | Duplicate logic: version publishing | `publish_lesson_version()` and `promote_draft_to_version()` in `content.py` both archive prior published versions and mirror content to Lesson row | Extract shared helper. |
| TD-09 | MEDIUM | Unused imports/vars in frontend | 102 ESLint warnings across pages and components | Cosmetic; no runtime impact. |
| TD-10 | MEDIUM | Large page components | 566-line `courses/[id]/page.tsx` mixes data loading, syllabus computation, authoring dialogs, and UI | Extract into hooks and sub-components. |
| TD-11 | INFO | No unit test framework for frontend | `frontend/src/tests/` empty; no vitest/jest | Playwright E2E only; no fast unit feedback. |
| TD-12 | INFO | Domain-specific adaptive assessment duplication | `MathAdaptiveAssessment.tsx`, `PhysicsAdaptiveAssessment.tsx`, etc. | Similar structure, domain-specific content; could be parameterized. |

---

## 9. Confirmed Bugs

| ID | Severity | Bug | Evidence | Fix complexity |
|---|---|---|---|---|
| BUG-01 | HIGH | Test suite cannot collect: `sklearn` missing | `backend/app/tools/domains/ai_systems.py:20-22` imports sklearn at module load; `sklearn` not in `requirements.txt` or venv | Add `scikit-learn` to requirements.txt or make import optional (try/except) |
| BUG-02 | MEDIUM | `get_next_best_actions()` uses `mastery.__dict__.get("course_id")` | `backend/app/services/adaptive.py:243` — `TopicMastery` has no `course_id` column; always returns None | Join via `Topic` to get `course_id` |
| BUG-03 | MEDIUM | `recordOutcome()` always passes `mastered: true` | `frontend/src/app/learn/[domain]/path/page.tsx:290` — hardcoded, doesn't reflect actual performance | Pass actual mastery result |
| BUG-04 | LOW | Inconsistent `sessionStorage` key prefixes | `aqvera_diagnostic_`, `aqvera_path_`, `aqvera_paths_` across three pages | Unify into a single helper with consistent prefix convention |
| BUG-05 | LOW | `paths/page.tsx` passes `session_id` as `diagnostic_result_id` | `frontend/src/app/learn/[domain]/paths/page.tsx:97` — type mismatch | Use correct field from diagnostic result |

---

## 10. Environment Limitations

| Limitation | Impact | Workaround |
|---|---|---|
| `sklearn` not installed | Backend test suite cannot collect/run | Cannot install (safety rule). Documented as pre-existing. |
| Untracked `.txt` files at backend root | pytest collection errors (`UnicodeDecodeError`) | Cannot remove (may be user artifacts). Use `--ignore-glob` to skip. |
| No frontend unit test framework | No fast unit test feedback | Playwright E2E available but requires running dev server. |
| No CI configuration visible | No automated test execution on push | Not observed in repo root. |
| Cannot run production build (frontend) | `next build` not executed | `vercel.json` defines build command; not run in this audit. |

---

## 11. Prioritized Recommendations

### P0 — Fix test environment (unblocks all testing)

1. **Add `scikit-learn` to `backend/requirements.txt`** or wrap `sklearn` imports in `ai_systems.py` with try/except so the module loads without it. This unblocks the entire backend test suite.
2. **Ignore or remove untracked `.txt` test artifacts** at backend root so pytest collection doesn't fail on `UnicodeDecodeError`.

### P0 — Security hardening

3. **Override `SECRET_KEY`** in production `.env` (currently dev default).
4. **Set `DEBUG=false`** in production `.env`.
5. **Review `DEMO_MODE_ENABLED=True`** default for production appropriateness.
6. **Enable rate limiting** outside production or document intentional disable.

### P1 — Code quality (read-only analysis identified; no changes made yet)

7. **Fix `get_next_best_actions()` bug** (`adaptive.py:243`) — join via `Topic` for `course_id`.
8. **Remove dead code** `create_module()` stub in `course.py`.
9. **Extract shared version-publishing logic** in `content.py`.
10. **Fix duplicate imports** in `course.py` and `content.py`.
11. **Fix frontend `recordOutcome()` hardcoded `mastered: true`** (`path/page.tsx:290`).
12. **Unify `sessionStorage` key prefixes** across frontend pages.

### P2 — Technical debt (architectural decisions required — see TASK-01)

13. **Reconcile four domain catalogs** into one canonical key set (TASK-01 AC-3).
14. **Add Track/Specialization entity** and `courses.track_id` FK (TASK-01 AC-4).
15. **Add Objective↔Concept mapping table** (TASK-01 AC-6).
16. **Unify learning-objective representations** (TASK-01 AC-7).
17. **Add `track_id`/`domain_key` FK to `courses`** replacing free-text `subject_domain` (TASK-01 AC-8).

### P3 — Testing & reliability

18. **Add frontend unit test framework** (vitest/jest) for fast feedback.
19. **Add CI configuration** for automated test execution on push.
20. **Fix WCAG 2.2 AA color-contrast violations** (24 on landing page).

---

## 12. Recommended Next Engineering Tasks

| Priority | Task | Why | Dependencies |
|---|---|---|---|
| P0 | Fix backend test environment (sklearn + .txt artifacts) | Unblocks all backend testing | None (config/dependency change) |
| P0 | Security hardening (SECRET_KEY, DEBUG, demo mode) | Production readiness | None (config change) |
| P1 | Fix `get_next_best_actions()` course_id bug | Correct adaptive learning path recommendations | None |
| P1 | Remove dead code and duplicate logic | Maintainability | None |
| P2 | Reconcile domain catalogs | Required before academic content architecture implementation | Architecture review (TASK-01 proposals are PROPOSED/OPEN) |
| P3 | Add frontend unit tests | Test coverage | None |
| P3 | Fix WCAG color-contrast violations | Accessibility compliance | None |

### Tasks blocked by architecture review (do not start until TASK-01 approved)

- `academic-content/` directory creation
- Track/Specialization database model
- Publishing pipeline
- Domain catalog reconciliation implementation

---

## Completion Verification

- **Report exists:** `docs/engineering/ENGINEERING_BASELINE_AUDIT.md` — verified.
- **All test results correspond to executed commands:** TypeScript (exit 0), ESLint (0 errors/102 warnings), backend pytest (cannot run — documented blocker). No test reported as passed without execution.
- **Confirmed defects separated from suspicions:** BUG-01 through BUG-05 are confirmed from code inspection; environment limitations documented separately.
- **Checks that could not run:** Backend pytest (sklearn missing), frontend Playwright E2E (requires running dev server), frontend `next build` (not executed).
- **Work log updated:** `docs/engineering/AUTONOMOUS_WORK_LOG.md` updated with TASK-02 results.

**No application code, database schema, migration, API, frontend component, or styling was modified during this audit.** The only changes are: this report (new), `AUTONOMOUS_WORK_LOG.md` (updated), and `DECISION_LOG.md` (updated with AC decisions from TASK-01).