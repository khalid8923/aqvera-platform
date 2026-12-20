# DECISION_LOG.md

# AQVERA — Decision Log

All architectural decisions are recorded here with a status:
- **DECIDED** — committed, implementation-ready
- **PROPOSED** — recommended but not yet committed
- **OPEN** — requires user input or further analysis
- **DEFERRED** — intentionally postponed to a later phase

---

## 1. Architectural Direction

**Decision:** Modular Monolith  
**Status:** DECIDED  
**Rationale:** Suitable for solo developer, private operation, clear module boundaries, allows future extraction into services if needed. No microservices, Kubernetes, or complex event-driven infrastructure without demonstrated requirement.

---

## 2. Frontend Stack

**Decision:** Next.js + TypeScript + React  
**Status:** PROPOSED  
**Rationale:** Strong documentation, AI-assisted development friendly, full-stack capability, React ecosystem for visualization libraries.  
**Alternatives considered:** Vue, Svelte, plain React + Vite.

---

## 3. Backend Stack

**Decision:** Python + FastAPI  
**Status:** PROPOSED  
**Rationale:** Strong AI/ML library ecosystem, FastAPI is productive and well-documented, good for AI orchestration and document processing.  
**Alternatives considered:** Node.js/Express, Go, Java Spring.

---

## 4. Database

**Decision:** SQLite (Phase 1), PostgreSQL (target)  
**Status:** PROPOSED (Phase 1) / PROPOSED (target)  
**Rationale:** PostgreSQL is not installed in the environment and Docker is unavailable, so PostgreSQL cannot be provisioned for Phase 1. SQLite is used via SQLAlchemy 2.x with Alembic migrations to keep the same ORM and migration approach. The modular monolith design allows migration to PostgreSQL in Phase F without changing application code.  
**Deviation from docs:** docs/engineering/TECHNOLOGY_DECISIONS.md lists PostgreSQL as PROPOSED; this is a Phase 1 substitution documented here.

---

## 5. Vector Search

**Decision:** pgvector (initially)  
**Status:** PROPOSED  
**Rationale:** Keeps vector search within PostgreSQL, avoids introducing a separate vector database, suitable for initial scale.  
**Alternatives considered:** Pinecone, Weaviate, Milvus, Qdrant.

---

## 6. Background Processing

**Decision:** Redis + worker queue (e.g., RQ or Celery)  
**Status:** PROPOSED  
**Rationale:** Separates long-running document processing and AI tasks from HTTP request handling.  
**Alternatives considered:** In-process background tasks, database-backed queue.

---

## 7. File Storage

**Decision:** S3-compatible object storage  
**Status:** PROPOSED  
**Rationale:** Standard for file uploads, works with MinIO for local development.  
**Alternatives considered:** Local filesystem, Azure Blob, Google Cloud Storage.

---

## 8. AI Provider Strategy

**Decision:** Provider Abstraction Layer with multiple adapters  
**Status:** DECIDED  
**Rationale:** AQVERA must not depend on a single commercial AI API. Providers are replaceable without rewriting teaching methodology or core business logic.  
**Initial providers:** TBD (OPEN — to be selected).

---

## 9. Teaching Methodology

**Decision:** Versioned, testable, provider-independent standard teaching methodology  
**Status:** DECIDED  
**Rationale:** Core requirement — teaching quality must not rely exclusively on prompt instructions. Structured workflows, output contracts, validation rules, and evaluation criteria required.

---

## 10. Knowledge Tracing (Initial Algorithm)

**Decision:** Rule-based mastery estimation (replaceable)  
**Status:** PROPOSED  
**Rationale:** Do not implement unnecessarily complex algorithms before enough meaningful data. Rule-based is explainable and practical initially; Bayesian Knowledge Tracing is a possible later enhancement.  
**Alternatives considered:** Bayesian Knowledge Tracing, Deep Knowledge Tracing.

---

## 11. Initial Academic Domain

**Decision:** Mathematics  
**Status:** OPEN (recommended)  
**Rationale:** High academic usefulness, strong visual learning opportunities (graphing, equations), deterministic validation possible for numerical answers, representative materials available.  
**Alternatives:** Computer Science, Physics, Languages.

---

## 12. Smallest Coherent Vertical Slice (MVP)

**Decision:** Single course in Mathematics → content upload → course generation → lesson → assessment → learner model update → adaptive recommendation  
**Status:** PROPOSED  
**Rationale:** Proves the complete academic workflow end-to-end.

---

## 13. Visualization Strategy

**Decision:** Deterministic rendering preferred for mathematical/scientific content; AI-generated descriptions only where correctness is not critical  
**Status:** PROPOSED  
**Initial capability:** Function graphing / equation visualization (Mathematics)  
**Status:** PROPOSED

---

## 14. Deployment

**Decision:** Private, self-hosted (Docker Compose recommended)  
**Status:** PROPOSED  
**Rationale:** Suitable for solo developer and private operation, avoids cloud complexity.  
**Alternatives considered:** Managed cloud services, Kubernetes.

---

## 15. Authentication

**Decision:** Password-based with secure hashing (bcrypt/argon2) + session management  
**Status:** PROPOSED  
**Alternatives considered:** OAuth only, magic links.

---

## 16. Knowledge Tracing Evidence

**Decision:** Distinguish direct assessment evidence from weaker behavioral signals  
**Status:** DECIDED

---

## 17. Evidence Immutability

**Decision:** Learning evidence records are immutable; corrections represented as new records; never silently rewrite historical assessment results  
**Status:** DECIDED

---

## 18. AI Output Validation

**Decision:** All important AI outputs validated against structured contracts (JSON schema); never bypass application validation  
**Status:** DECIDED

## 19. AI Tutor & Academic Tools Frontend Visual Redesign

**Decision:** Redesigned the AI Tutor chat workspace and Academic Tools Library as static, presentation-only frontend UI components mounted on `/tutor` and `/tools`, reusing AQVERA's design tokens (blue #2563EB, orange #C65A2E, white background, Inter/Crimson Text) and existing component primitives (Button, Badge, Field, Dialog, EmptyState, RichMessage, Math, Icons).  
**Status:** DECIDED  
**Rationale:** Delivers the premium academic learning workspace visual design (conversation area, message timeline, composer, context panel, tool library, tool cards/details, academic result templates) without implementing AI, tool execution, backend, or API changes. All content is static/sample and clearly marked illustrative; controls are presentation-only. Existing component source files (AiTutorPane, ToolBrowser, ToolLauncher) remain in the codebase untouched.

## 20. Programming Workspace Upgrade (Developer Studio)

**Decision:** Upgraded the Programming domain workspace to a Developer Studio IDE-inspired layout mounted on `/learn/programming/workspace`, reusing AQVERA's design system plus new Developer Studio tokens (slate, violet) and IDE icons (Terminal, Bug, Layout, Palette, Window, GitBranch).  
**Status:** DECIDED  
**Rationale:** Delivers a professional software development learning workspace with IDE-inspired layout (project explorer, code editor with line numbers + language selector, terminal, AI tutor chat, dev tool library grouped by Core/Advanced/Expert and category). Fetches existing programming tools from `/api/tools/catalog?domain=programming` without recreating them. All unavailable capabilities show honest states; code execution remains read-only preview. No ML/AI/Data Science tools included. Backend, APIs, AI behavior, and other domains untouched.

## 21. Engineering Workspace Upgrade (Engineering Blueprint)

**Decision:** Upgraded the Engineering domain workspace to an Engineering Blueprint layout mounted on `/learn/engineering/workspace`, reusing AQVERA's design system plus new blueprint tokens (blueprint, blueprint-deep, blueprint-light, blueprint-grid, measurement, schematic) and technical drawing icons (Ruler, Blueprint, Structural, Circuit, Drafting).  
**Status:** DECIDED  
**Rationale:** Delivers a professional engineering learning workspace with blueprint identity (technical drawing grids, measurement lines, schematics). Organizes the 20 existing engineering tools via the existing `/api/tools/catalog?domain=engineering` endpoint without recreating them. Implements a mandatory two-stage assessment flow (Foundation + Specialization) that connects to the existing `/api/study/assessments*` endpoints. Both stages must be completed before accessing the learning path. No ML/AI/Data Science content included. Backend, APIs, AI behavior, assessment logic, and other domains untouched. UI/UX only.

## 22. Mathematics Workspace Upgrade (Math Notebook)

**Decision:** Upgraded the Mathematics domain workspace to a Math Notebook layout mounted on `/learn/mathematics/workspace`, reusing AQVERA's design system plus new math tokens (math, math-deep, math-light, math-grid, math-muted) and mathematical icons (Pi, Sigma, Integral, CoordinatePlane, GraphLine).  
**Status:** DECIDED  
**Rationale:** Delivers a mathematical notebook workspace with grid backgrounds and elegant equation layouts. Organizes the 40 existing mathematics tools via the existing `/api/tools/catalog?domain=mathematics` endpoint without recreating them. Implements 11 learning paths and a mandatory two-stage adaptive assessment (Foundation + Specialized) connecting to the existing `/api/diagnostic*` endpoints. Both stages must be completed before entering a learning path. Formula library connects formulas to their existing tools. No ML/AI/Data Science content included. Backend, APIs, AI behavior, diagnostic engine, assessment logic, and other domains untouched. UI/UX only.

---

**Status:** DECIDED

## 23. Statistics Workspace Reorganization (Data Analytics Studio)

**Decision:** Upgraded the Statistics domain workspace to a Data Analytics Studio layout mounted on `/learn/statistics/workspace`, reusing AQVERA's design system plus new analytics tokens (analytics, analytics-deep, analytics-light, analytics-grid, analytics-muted, heatmap, heatmap-light) and analytical icons (Heatmap, BarChart, DataTable, Scatter).  
**Status:** DECIDED  
**Rationale:** Delivers a data analytics studio workspace with elegant analytical dashboards, data tables, chart-focused layouts, heatmaps, and visualization panels. Organizes the 40 existing statistics tools via the existing `/api/tools/catalog?domain=statistics` endpoint without recreating them. Implements 8 learning paths and a mandatory two-stage adaptive assessment (Foundation + Specialized) connecting to the existing `/api/diagnostic*` endpoints. Both stages must be completed before entering a learning path. Formula library connects statistical formulas to their existing tools. Backend, APIs, AI behavior, diagnostic engine, assessment logic, and other domains untouched. UI/UX only.

---

**Status:** DECIDED

## 24. Physics Workspace Reorganization (Experimental Physics Lab)

**Decision:** Upgraded the Physics domain workspace to an Experimental Physics Lab layout mounted on `/learn/physics/workspace`, reusing AQVERA's design system plus new physics tokens (physics, physics-deep, physics-light, physics-grid, physics-muted, vector, vector-light) and scientific icons (Vector, Wave, Grid, Experiment, Force).  
**Status:** DECIDED  
**Rationale:** Delivers an experimental physics lab workspace with subtle vector diagrams, wave patterns, motion illustrations, coordinate grids, and scientific measurement-inspired components with restrained cyan accents. Organizes the 40 existing physics tools via the existing `/api/tools/catalog?domain=physics` endpoint without recreating them. Implements 9 learning paths and a mandatory two-stage adaptive assessment (Foundation + Specialized) connecting to the existing `/api/diagnostic*` endpoints. Both stages must be completed before entering a learning path. Formula library connects physics formulas to their existing tools. Backend, APIs, AI behavior, diagnostic engine, assessment logic, and other domains untouched. UI/UX only.

---

**Status:** DECIDED

## 25. Chemistry Workspace Reorganization (Molecular Laboratory)

**Decision:** Upgraded the Chemistry domain workspace to a Molecular Laboratory layout mounted on `/learn/chemistry/workspace`, reusing AQVERA's design system plus new chemistry tokens (chemistry, chemistry-deep, chemistry-light, chemistry-grid, chemistry-muted, molecule, molecule-light) and scientific icons (Molecule, Bond, Reaction, Beaker, PeriodicTable).  
**Status:** DECIDED  
**Rationale:** Delivers a molecular laboratory workspace with molecular structures, bonding diagrams, periodic-table-inspired layouts, reaction equation panels, laboratory-style experiment cards, and restrained teal accents. Organizes the 40 existing chemistry tools via the existing `/api/tools/catalog?domain=chemistry` endpoint without recreating them, verified against the actual source (20 Core, 10 Advanced, 10 Expert). Implements 10 learning paths and a mandatory two-stage adaptive assessment (Foundation + Specialized) connecting to the existing `/api/diagnostic*` endpoints. Both stages must be completed before entering a learning path. Formula library connects chemistry formulas to their existing tools. Backend, APIs, AI behavior, diagnostic engine, assessment logic, and other domains untouched. UI/UX only.

---





| # | Decision | Why It Matters |
|---|----------|----------------|
| O2 | Initial AI provider(s) | Determines which adapters to build first |
| O3 | Initial academic domain | Mathematics recommended, but user may prefer another |
| O4 | Database hosting (local vs managed) | Deployment detail |

---

## DEFERRED Decisions

| # | Decision | Reason |
|---|----------|--------|
| D1 | Multi-tenancy / organization support | Not needed for private operation |
| D2 | Mobile native apps | Desktop + mobile browser layouts only |
| D3 | Public SaaS launch requirements | Future consideration |
| D4 | Bayesian Knowledge Tracing | Later enhancement after sufficient data |

---

## Phase 1 Implementation Decisions

| # | Decision | Status | Rationale |
|---|----------|--------|-----------|
| P1-1 | Frontend: Next.js + TypeScript + Tailwind CSS | DECIDED | Node.js v26 available; matches docs recommendation |
| P1-2 | Backend: Python + FastAPI + SQLAlchemy 2.x | DECIDED | Python 3.14 available; matches docs recommendation |
| P1-3 | Database: SQLite (Phase 1), PostgreSQL (target) | DECIDED | PostgreSQL/Docker unavailable; SQLite via SQLAlchemy keeps same ORM/migration path |
| P1-4 | Migrations: Alembic | DECIDED | Matches docs; works with SQLite and PostgreSQL |
| P1-5 | Auth: Local dev access mode (server-side identity, not production auth) | SUPERSEDED | Dev-user fallback removed; all protected routes require valid JWT |
| P1-6 | API: REST with typed Pydantic schemas | DECIDED | Matches FastAPI convention |
| P1-7 | Testing: pytest (backend), Playwright (E2E) | DECIDED | Matches docs; pytest available via pip |

---

## Phase 2 Implementation Decisions (This Continuation)

| # | Decision | Status | Rationale |
|---|----------|--------|-----------|
| P2-1 | Auth: Remove development-user fallback from `get_current_user()` | DECIDED | Critical security fix. No silent default user. All protected routes require valid JWT bearer token; unauthenticated requests receive 401. `get_or_create_dev_user()` removed from auth and course services. |
| P2-2 | Frontend: Migrate all protected API calls from raw `fetch` to `apiFetch` | DECIDED | Dashboard, courses, course workspace, and resources pages now use the auth-aware `apiFetch` client with automatic bearer token injection. Sign-in-required gating added for unauthenticated users. |
| P2-3 | Migrations: Write complete initial Alembic migration with all table definitions | PARTIAL | Replaces empty migration that relied on `create_all()`. Migrations are additive only (no table/column drops). New migration `i1j2k3l4m5n6` adds `comprehension_questions.mastery_recorded` and applies via `alembic upgrade head`. `alembic check` reports pre-existing model/migration drift unrelated to this change (`courses.owner_id` FK ondelete, `student_profiles.onboarding_completed` nullable) plus a minor `server_default` vs `default` difference on the new `mastery_recorded` column; the migration itself applies cleanly and the DB is at the head revision. |
| P2-4 | Email: Expose honest configuration state via `/auth/email/config` | DECIDED | SMTP settings added to `.env.example` and `Settings`. `EmailService` raises `EmailNotConfiguredError` when SMTP is absent. No fake email-sending claims. |
| P2-5 | Background processing: In-process daemon threads instead of Redis/Celery | DECIDED | Redis/Docker unavailable. Material processing runs in a daemon thread; clients poll `/materials/{id}/status`. Thread registry prevents duplicate processing. Revisit for production scale. |
| P2-6 | Spaced repetition: SM-2 algorithm for flashcard reviews | DECIDED | Simple, explainable, deterministic. Tracks interval, ease factor, repeat count, lapses, next review date. Bayesian KT deferred (D4). |
| P2-7 | Topic mastery: Evidence-based deterministic learning-rate update | DECIDED | Mastery estimated from actual assessment results (not predictions). Updates via `mastery += lr * (signal - mastery)` with evidence-count-based confidence. |


---

## Public Release Decisions

| # | Decision | Status | Rationale |
|---|----------|--------|-----------|
| PR-1 | Publish the platform as a public GitHub repository under an explicit no-license notice | DECIDED | The source is published for transparency and review. No open-source license was authorized, so no license file was added. |
| PR-2 | Exclude local databases, uploads, caches, test reports, generated screenshots, and vendored tooling from tracking | PARTIAL | `backend/.release-backup-20261205-2350/` (aqvera.db.bak + 92 upload files) removed from git tracking via `git rm --cached`; .gitignore updated to cover `.release-backup-*/`, `*.db.bak`, `*.sqlite.bak`, root `aqvera.db`, `*.db`, `*.sqlite`. Local files preserved and backed up outside git. Git history rewrite NOT performed (no force push per policy); sensitive data remains recoverable from commit `09a6acd` in history. |
| PR-3 | Keep only \.env.example\ with placeholders; all real configuration stays in \ackend/.env\ | DECIDED | Prevents credential leakage. \.gitignore\ now covers environment files, keys, databases, dumps, logs, uploads, and local tooling. |
| PR-4 | Maintain a clean public repository; private legacy archive NOT created | BLOCKED | Force-push and history rewrite are prohibited by policy. No legacy archive repository was created. Sensitive data (400 user records in aqvera.db.bak, ~92 upload files) remains in git history at commit `09a6acd` and is recoverable by SHA. History cleanup requires `git filter-repo`/BFG + force push, which is blocked pending policy review. |
| PR-5 | Record feature status honestly as implemented, partial, or planned | DECIDED | \README.md\ distinguishes 8 working, 21 partial, and 107 not-implemented/UI-only capabilities, matching \rtifacts/full-transformation/FEATURE_REGISTRY.md\. |

---

## Phase 1: Complete Learning Journey (this continuation)

| # | Decision | Status | Rationale |
|---|----------|--------|-----------|
| PJ-1 | New domain models: Lesson, Enrollment, LessonProgress + course detail fields | DECIDED | The existing model had courses and topics but no lesson content, no enrollment, and no lesson progress — making the "start learning → track → resume" journey impossible. Added to backend/app/models/course.py with Alembic migration a3f7d1e2c4b6_add_learning_journey_models.py. Additive only; existing tables/columns preserved via app/db/schema_compat.py. |
| PJ-2 | Course content and enrollment are owner-scoped; no public catalog of other users' courses | DECIDED | AQVERA's course model is user-owned (no public catalog exists and none may be fabricated per constraints). Discovery surfaces the student's own courses organized by academic section, with honest empty states when no lessons exist. |
| PJ-3 | Lesson content stored as lightweight structured text (headings, fenced code blocks, blockquotes, paragraphs) rendered client-side | DECIDED | Avoids introducing a rich-text editor or new dependency. A small parser renders the lesson body into readable headings, paragraphs, code blocks, and blockquotes. |
| PJ-4 | Progress persists via LessonProgress + Enrollment.last_accessed_at/last_lesson_id; "Continue learning" on /progress and course workspace | DECIDED | Connected actual student activity (marking a lesson complete) to persistent DB records. Progress restores after refresh/login. No hardcoded percentages. |
| PJ-5 | Assessments already connected to TopicMastery via complete_attempt; no new adaptive logic added | DECIDED | Existing assessment → mastery path was preserved and surfaced in the journey; no fake mastery claims or fabricated recommendations. |

---

## Phase 2: Complete User Experience & AI-Powered Learning (this continuation)

| # | Decision | Status | Rationale |
|---|----------|--------|-----------|
| PX-1 | AiPanel is context-aware: accepts courseId + lessonId + lessonTitle, passes lesson_id + mode to /ai/tutor/ask | DECIDED | The existing Tutor service already supported modes (explain/simplify/step_by_step/examples/practice/summary/misconception) and lesson_id, but the frontend hardcoded lesson_id=null and offered no explanation choices. Wired lesson context through Shell → AiPanel and added a real mode selector with distinct default questions per mode. No new backend needed. |
| PX-2 | Explanation modes are functional (distinct `mode` + prefilled question), not decorative | DECIDED | Each mode chip sets the tutor `mode` and prefill the input with a mode-appropriate question, so the tutor actually behaves differently (per Tutor.mode_instructions). Student can change approach at any time. |
| PX-3 | Lesson page connects to AI Tutor via "Ask AI tutor" button opening AiPanel with lesson context | DECIDED | Shell's AiPanel is now controllable (aiPanelOpen/onAiPanelOpenChange) so the lesson page can open the companion pre-bound to the current course + lesson. Lesson and tutor feel connected. |
| PX-4 | Dashboard adds "What should I learn next?" recommendations from /api/student/recommendations (real mastery evidence) | DECIDED | Existing adaptive.get_next_best_actions endpoint already produced evidence-grounded next-best actions; surface them on the home screen so students understand what to learn next and why. No fabricated stats. |
| PX-5 | Multimodal (audio/image generation) left unavailable | DECIDED | The ai/multimodal directory is empty and no zero-cost speech/image capability is verified. Per zero-cost policy, no paid calls and no simulated features; capability honestly left unavailable rather than simulated. |
| PX-6 | Navigation, course detail, and progress pages preserved from Phase 1; no rewrite | DECIDED | These already satisfied navigation, active states, empty/error/loading states, and ownership. Phase 2 polishes rather than replaces stable systems. |

---

## Final Gap Closure: Public Course Catalog

| # | Decision | Status | Rationale |
|---|----------|--------|-----------|
| FG-1 | Add `is_published` (default `False`) to the `courses` table via Alembic migration `c3a7f9e2b1d4_publish_flag_on_courses.py`; existing courses remain private by default | DECIDED | The Course model was owner-scoped with no publishing flag, so no course could be discovered by other students. Additive column only; also registered in `app/db/schema_compat.py` for backward-compatible existing databases. |
| FG-2 | Course owners can publish/unpublish their own courses via `POST /courses/{id}/publish` and `/unpublish`; published courses discoverable by any authenticated student via `GET /courses/public` and `GET /courses/public/{id}` | DECIDED | Implements the missing public catalog while preserving ownership: draft/unpublished courses stay private, and only the owner may toggle publishing. |
| FG-3 | Enrollment and lesson/course-content access restricted to published courses (or courses the user owns); students cannot edit another owner's courses | DECIDED | `create_enrollment` rejects enrollment in unpublished non-owned courses; `get_course_for_student` / `get_course_for_content` gate details, lessons, and progress behind publication + enrollment. Frontend authoring UI (topics, lessons, content) is owner-only. |
| FG-4 | Frontend: public catalog page (`/catalog`), publish/unpublish + authoring fields in CourseFormDialog, course detail supports public student view and owner authoring | DECIDED | Delivers the student-facing discovery + creator publishing workflow end to end, validated by E2E two-user tests. |

---

## Deterministic Academic Tools and Chat Integrity (this continuation)

| # | Decision | Status | Rationale |
|---|----------|--------|-----------|
| DT-1 | Implement 240 deterministic tools in `backend/app/tools/` (40 per domain; 20 Core, 10 Advanced, 10 Expert) with stable namespaced IDs | DECIDED | Each tool performs its advertised primary computation with validated inputs. The registry is the source of truth for catalog counts, level splits, and availability. |
| DT-2 | Expose `GET /tools/catalog`, `POST /tools/execute`, and owner-scoped `GET /tools/results`; persist results in `tool_results` only when a `conversation_id` is supplied | DECIDED | Keeps standalone calculations stateless while allowing exam-relevant results to remain attached to the conversation that produced them. |
| DT-3 | Execute student code only inside an approved Docker sandbox; report `unavailable` when no daemon/image exists | DECIDED | Never execute untrusted student code in the FastAPI host process. The three sandbox tools have no host fallback. |
| DT-4 | Label simplified scientific models with explicit assumptions and warnings | DECIDED | VSEPR, crystal-field, Hückel, DNA-melting, hydropathy, and clinical calculators are educational approximations, not experimental validations or diagnoses. |
| DT-5 | Persist the user message once via the conversations endpoint and the assistant message once via `/ai/tutor/ask`; regenerate through `/ai/tutor/regenerate` which replaces the existing row | DECIDED | Eliminates duplicate messages and stale branches. Regeneration truncates later turns only after generation succeeds, so provider failure preserves the existing conversation. |
| DT-6 | Store chat attachments as JSON metadata on the message with `material_id`, and forward those IDs to tutor retrieval | DECIDED | Supports attachment-only and mixed messages without a separate attachment table, while preserving a link to the processed material. |
| DT-7 | Use one reusable `ToolBrowser`/`ToolLauncher`/`ToolResultsPanel` surface on `/tools` and inside chat | DECIDED | Avoids duplicate tool UIs, keeps filtering and result rendering consistent, and connects saved results to the conversation. Existing AQVERA tokens and components are reused; no new design language. |
| DT-8 | Scope the cached AI runtime to the running event loop | DECIDED | `httpx.AsyncClient` connection pools are loop-bound. Caching a runtime across `TestClient` loops produced `Event loop is closed` failures; loop-scoped caching fixes the order-dependent test failure without changing provider behavior. |
| DT-9 | Keep the retired external diagnostic probe as a skipped test and replace `networkidle` waits in audit specs with `load` plus a short settle | DECIDED | The probe targets a retired Cloudflare tunnel and is not a product assertion. `networkidle` never settles reliably under the Next.js dev server, causing false timeouts in screenshot and axe audits. |
| DT-10 | Report tool status as 237 successful executions and 3 Docker-unavailable executions, not as 240/240 product acceptance | DECIDED | Honest evidence: implementation and default-input verification are complete, but sandbox execution and owner product sign-off remain outstanding. |

---

## Experience 2.0: Complete Product, UX/UI Redesign & AI Agent Transformation

| # | Decision | Status | Rationale |
|---|----------|--------|-----------|
| EX2-1 | New three-color visual identity: Pure White 60%, Baby Blue 30%, Orange 10% | DECIDED | Owner directive. Replaces legacy sage/terracotta/paper palette. Pure white backgrounds, baby-blue for navigation/sidebar (30%), orange for primary CTAs and highlights (10%). |
| EX2-2 | Primary buttons: Ink background (#17324D) with white text — WCAG AA 12.6:1 contrast | DECIDED | Owner complained about unreadable blue buttons. Ink provides professional dark contrast, baby-blue reserved for secondary surfaces/focus rings, orange for accents. |
| EX2-3 | Design system via CSS variables + Tailwind 4 | DECIDED | Native browser support, no build step for tokens, works with Tailwind 4's `@theme` directive. Single source of truth in `globals.css` and `MASTER.md`. |
| EX2-4 | Floating AI Agent with three capability levels (Ask, Navigate, Plan) | DECIDED | Level 1: chat/explain. Level 2: typed navigation actions (client-side routing). Level 3: server-authorized creation actions (study plans, flashcards, quizzes, bookmarks) with confirmation dialogs. |
| EX2-5 | Agent action architecture: TypeScript types + Pydantic validation + server endpoints | DECIDED | Prevents LLM hallucination, enables validation, authorization, and audit trail. 19 actions defined, 11 navigation (instant), 4 creation (server). |
| EX2-6 | Voice interaction: Batch mode only (REST endpoints) — honest capability reporting | DECIDED | Real-time WebRTC requires infrastructure not yet built. REST: `/api/voice/transcribe`, `/api/voice/synthesize`, `/api/voice/status`. UI shows "Batch mode only" badge. Provider fallback: Deepgram→Groq (STT), ElevenLabs→Cartesia (TTS). |
| EX2-7 | Command palette (⌘K) for global quick actions | DECIDED | 8 navigation commands, fuzzy search, keyboard navigation. Accessible from AI panel and globally. |
| EX2-8 | Landing page redesign: "Learn Smarter. Understand Deeper." hero + honest feature list | DECIDED | No fake testimonials, ratings, or usage stats. Clear value prop, methodology explanation, available-today checklist. |
| EX2-9 | Onboarding: 5-step progressive, skippable, stores preferences | DECIDED | Language, interests, current level, goals, available time. Each step has Skip. Data personalizes dashboard/catalog. |
| EX2-10 | Dashboard: Continue Learning card + course grid + quick actions + honest empty states | DECIDED | Populated state shows last course/lesson with progress. Empty state guides to catalog. No fake stats. |
| EX2-11 | Course catalog: search + filters + URL persistence + table/card responsive views | DECIDED | Debounced search, filters in URL (shareable), table desktop / cards mobile, status badges. |
| EX2-12 | Course workspace: breadcrumb + metadata grid + Phase 2 honest placeholders | DECIDED | Materials/Learning Activities/Progress tabs show "Coming in Phase 2" not fake functionality. |
| EX2-13 | Accessibility: WCAG 2.2 AA target — skip links, focus rings, semantic HTML, RTL, reduced motion | DECIDED | All interactive elements have focus rings, skip links on all pages, logical properties for RTL, `prefers-reduced-motion` disables animations. |
| EX2-14 | Responsive: 390/768/1280/1440 breakpoints, drawer nav mobile, persistent sidebar desktop | DECIDED | Mobile: hamburger→drawer, 1-col grids, full-screen dialogs. Desktop: persistent sidebar, 3-col capped at 1200px. |
| EX2-15 | TypeScript strict + ESLint zero errors/warnings | DECIDED | All new code passes strict mode. Lint clean. |
| EX2-16 | Documentation: Reference analysis, design system, UX blueprint, user flows, implementation report, acceptance matrix | DECIDED | 6 new docs in `docs/design/`, `docs/product/`, `docs/implementation/`. |

---

## Final Learning System Completion (this continuation)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| FD-1 | Numerical answers graded with relative + absolute tolerance (`max(0.01, 0.01 * |correct|)`) instead of a fixed `0.001` absolute tolerance | DECIDED | A fixed absolute tolerance is too strict for large values and too loose for small ones; combined tolerance handles both. Verified by backend unit tests. |
| FD-2 | Short-answer answers graded against an explicit, structured rubric (rubric keywords or verified answer-key overlap), mapped to correct/partial/undetermined | DECIDED | Missing answer key or rubric yields `undetermined` (never incorrect). Verified by backend unit tests. |
| FD-3 | Mastery updates idempotent via new `comprehension_questions.mastery_recorded` flag (Alembic migration `i1j2k3l4m5n6`, additive, column-existence guard); retries do not duplicate `AssessmentAttempt`/`TopicMastery` | DECIDED | `alembic upgrade head` applies cleanly; `_record_attempt_for_mastery` returns early when flag already set and commits the flag. Verified by backend unit test. |
| FD-4 | Automatic first-login redirect: authenticated students with incomplete onboarding redirected to `/onboarding`; completed students not redirected; exempt paths (`/onboarding`, `/login`, `/register`, `/settings`) prevent loops; survives refresh | DECIDED | Implemented in `AuthContext` via `maybeRedirectToOnboarding` after profile load. Verified by Playwright E2E (desktop/mobile/tablet). |
| FD-5 | Frontend API calls to `/student/*` and `/adaptive/*` prefixed with `/api/` so the Next.js dev-server proxy forwards them to the backend | DECIDED | `next.config.ts` only proxies `/api/*` and `/ai/*`; un-prefixed calls hit Next.js (404). Affected: onboarding status/save/complete, settings profile/preferences, adaptive session/question/answer/complete, AuthContext onboarding status. |
| FD-6 | Pro Max mode in Adaptive Teaching: `mode` field on `AdaptiveStartRequest` (`standard`\|`pro_max`); Pro Max validated against `pro_max_chat_model()` and surfaces an honest 400 when no eligible model exists; never silently falls back to a paid provider | DECIDED | Reuses existing eligible-model system (`KILO-3`). Mode stored in `session_data`. Verified by backend unit tests. |
| FD-7 | Arabic translations + RTL: `src/lib/translations.ts` (EN/AR dictionary for onboarding, settings academic profile, adaptive teaching), `useTranslation` hook, `LangDirection` client component sets `dir`/`lang` on `<html>`; logical CSS properties and `dir` on inputs for mixed content | DECIDED | Preserves English UI; does not translate API identifiers, DB fields, or code identifiers. |
| FD-8 | Playwright E2E suite (`frontend/tests/student-journey.spec.ts`) covering the student journey: sign in → onboarding redirect → six steps → refresh survival → no re-redirect → settings profile edit → adaptive loop (correct/incorrect → diagnosis → adapted explanation → mastery once → complete) → second-user isolation | DECIDED | 15 tests pass across desktop, mobile-chrome (Pixel 7), and tablet-chrome (iPad Air). API-driven via `page.request` plus UI for redirect/refresh flow. |


---

## KILO Continuation — Academic Grounding + AI Chat Upgrade + Pro Max

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| KILO-1 | Retrieval reports `method=bm25` (no chunk embeddings) and `method=hybrid` when chunk embeddings exist; removed the `bm25 <= 0` skip so semantic-only candidates contribute | DECIDED | The skip eliminated embedding-only matches, making retrieval effectively keyword-only. DB currently has 0 embeddings, so method honestly reports `bm25`; when embeddings are added, hybrid ranking engages automatically. |
| KILO-2 | `mode` request field accepts `"standard"` \| `"pro_max"` (default `standard`); legacy explanation styles remain backward-compatible and are treated as standard depth | DECIDED | Keeps existing clients working. Pro Max routes to a validated eligible model with deeper retrieval (top_k=10 vs 5) and honors the same budgets/rate limits as standard. |
| KILO-3 | Pro Max model resolved via `pro_max_chat_model()` from `AQVERA_PRO_MAX_MODEL` env; must be registered, active, and support `TUTOR_EXPLANATION`; paid models are blocked by zero-dollar budget and surface as honest unavailable | DECIDED | No hardcoded unverified model names; no silent paid fallbacks; Pro Max never pretends to run when it cannot. |
| KILO-4 | Budget `check_budget` documents SQLite `FOR UPDATE` unavailability and relies on idempotent `record_usage` (unique request_id) plus single-worker ingress for quota safety | DECIDED | Bundled SQLite lacks row locks; no shared infra (Redis) introduced. Count-then-insert risk mitigated by idempotent usage recording. |
| KILO-5 | Answer cache key scoped by `user_id` to prevent cross-student answer-cache collisions | DECIDED | Process-local cache is not shared across workers; user-scoped keys prevent one student's answers being served to another. |
| KILO-6 | AI chatbot launcher identity: mint-green surface `#DDF8E7`, accent `#8AD7A5`, dark-green `#17633D` icon — a documented page-specific exception to MASTER.md; core 60/30/10 white/blue/orange palette preserved, primary buttons remain orange | DECIDED | Mint is a distinct AI-chatbot identity only, not a platform-wide recolor. Uses existing `SparkIcon` (no new icon library). |
| KILO-7 | UI/UX Pro Max (`ui-ux-pro-max`) installed at `.agents/skills/ui-ux-pro-max` and used to review the new onboarding and adaptive teaching interfaces | DECIDED | The skill is present in the local FLASH project directories; no separate `npm install` required. New interfaces were reviewed against it and implemented per AQVERA's MASTER.md design system (60% white / 30% baby blue / 10% orange, orange primary CTA with dark Ink text) plus logical CSS properties and RTL support. |

---

## KILO Continuation — Student Onboarding & Adaptive Teaching Loop

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| KILO-8 | StudentProfile extended with 17 new structured fields (education_level, country, institution_type, institution_name, faculty, department, academic_year, subjects, learning_goals_list, learning_difficulties, preferred_teaching_language, explanation_preferences, teaching_interaction_pref, daily_study_time, study_plan_preference, onboarding_completed, onboarding_step, profile_updated_at); legacy fields preserved for backward compatibility | DECIDED | Extends existing model rather than duplicating; all new fields use JSON or typed columns with Pydantic validation; Alembic migration `g7h8i9j0k1l2` applies additively with column-existence guards. |
| KILO-9 | Onboarding API: `GET /student/onboarding/status`, `POST /student/onboarding/save` (wrapped body with `profile` + `step`), `POST /student/onboarding/complete`; ownership enforced via existing `get_current_user` dependency | DECIDED | Reuses existing `student_preferences` service; `save_onboarding_progress` accepts `StudentProfileUpdate` nested under `profile` key with optional `step`; all endpoints scoped to authenticated user's own profile. |
| KILO-10 | Frontend onboarding replaced with 6-step progressive flow (Education, Academic Information, Academic Interests, Learning Goals, Learning Preferences, Study Habits); conditional university/school fields; skip optional steps; auto-save progress; restore incomplete onboarding; RTL/LTR support | DECIDED | Replaces the previous 6-step onboarding at `frontend/src/app/onboarding/page.tsx` without duplicating; uses existing `Shell`, `PageContainer`, `Field`, `Button`, `Alert` components; progress indicator and per-step validation. |
| KILO-11 | Settings page extended with Academic Profile section for editing all onboarding fields post-completion | DECIDED | Adds `academicProfileEdit` toggle, `loadAcademicProfile`/`updateAcademicProfile` functions; reuses existing `Field` and `Alert` components; no new dependencies. |
| KILO-12 | Adaptive teaching loop models: `AdaptiveSession`, `ComprehensionQuestion`, `DiagnosisResult` with Alembic migration `h9i0j1k2l3m4`; phases: understand → teach → test → diagnose → adapt → track | DECIDED | New tables in `student.py` model; adaptive session tracks phase, diagnosis, adaptation count; comprehension questions reuse verified `AssessmentQuestion` when available or create AI-grounded questions; diagnosis uses deterministic rules for objective/numerical answers and keyword-overlap for short answers. |
| KILO-13 | Adaptive teaching API: `POST /adaptive/session`, `GET /adaptive/session/{id}`, `GET /adaptive/session/{id}/status`, `GET /adaptive/session/{id}/question`, `POST /adaptive/session/{id}/answer`, `POST /adaptive/session/{id}/complete`; all endpoints user-scoped | DECIDED | Mastery updates flow through existing `update_mastery_from_attempt` path; AI never assigns mastery directly; idempotent via unique request flow; existing `AssessmentAttempt`/`AssessmentAnswer` infrastructure reused for evidence. |
| KILO-14 | Adaptive teaching UI added to `AiPanel` as collapsible section; supports start session, view explanation with sources, answer comprehension question, see diagnosis (correct/incorrect/partial with issue type), receive adapted explanation, retry/continue/exit | DECIDED | Integrated into existing AiPanel component; uses existing `Button`, `Field`, `Alert`, `Icons`; Standard and Pro Max modes preserved; no replacement of chat composer or conversation persistence. |
| KILO-15 | UI/UX Pro Max (`ui-ux-pro-max`) installed at `.agents/skills/ui-ux-pro-max` and used to review the new onboarding and adaptive teaching interfaces | DECIDED | The skill is present in the local FLASH project directories; no separate `npm install` required. New interfaces were reviewed against it and implemented per AQVERA's MASTER.md design system plus logical CSS properties and RTL support. |

---

## Security Audit Remediation (Phase 0 — this session)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| S-1 | Remove `backend/.release-backup-20261205-2350/` (aqvera.db.bak with 400 user records + ~92 upload files) from git tracking | DECIDED | Files removed via `git rm --cached`; local files preserved and backed up to secure location outside git. `.gitignore` updated to prevent re-tracking. Commit `a6e88db` on `release/15-user-launch`. |
| S-2 | Rewrite `.gitignore` to cover all sensitive patterns | DECIDED | Added `.release-backup-*/`, `*.db.bak`, `*.sqlite.bak`, root `aqvera.db`, `*.db`, `*.sqlite`, `backend/data/`, `backend/uploads/`, `*_private.txt`. |
| S-3 | Rewrite README with honest implementation status and security notices | DECIDED | Removed false claims ("no secrets committed", "Gitleaks audit performed"). Added honest feature matrix (8 verified, 21 partial, 107 not-implemented/UI-only). Added security notice about historical data exposure. |
| S-4 | Do NOT push to origin/release/15-user-launch | BLOCKED | Sensitive data remains in git history at commit `09a6acd`. Pushing would make cleanup public but history would remain accessible. History cleanup requires `git filter-repo`/BFG + force push (prohibited). |
| S-5 | 16 real API keys in untracked `backend/.env` require rotation | DOCUMENTED | Keys for Gemini, Groq, OpenRouter, ElevenLabs, Cartesia, Deepgram + JWT SECRET_KEY exist only in local working tree (untracked, gitignored). Not on GitHub. Rotation recommended before any production use. |

## Task 1 — Universal Adaptive Learning Engine (this session)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| UA-1 | New universal domain-driven academic knowledge architecture: `academic_domains` → `subjects` → `concepts` with a `concept_prerequisites` self-referential graph. Additive Alembic migration `a1b2c3d4e5f6_add_universal_adaptive_learning.py` (down_revision `b7c8d9e0f1a2`). | DECIDED | Reusable across all academic fields; prerequisite graph drives sequencing and remediation. No existing table modified; new tables registered in `app/models/__init__.py` and `app/models/base.Base.metadata`. |
| UA-2 | Diagnostic assessment engine: deterministic adaptive question selection from the concept graph; starts at foundational concepts (no unmet prerequisites); correct answers unlock dependents, failed answers trigger prerequisite remediation; mastered concepts not re-asked; each concept classified unknown / partial / mastered. Persists `diagnostic_sessions`, `diagnostic_questions`, `diagnostic_answers`, `diagnostic_results`, and rolls the outcome into `StudentProfile`. | DECIDED | No live AI provider required (zero-cost policy). Verified: complete beginner, overestimating student, prerequisite remediation, persistence to student profile. |
| UA-3 | Personalized learning path engine: `generate_learning_path` builds prerequisite-remediation steps first, then learn/practice steps at/above the diagnosed level, then an assessment checkpoint; `record_step_outcome` revises the path (inserts revision steps on poor performance, advances on mastery) and records `PathRevision` history. | DECIDED | Every recommendation carries a traceable rationale tied to diagnostic results or observed performance. Paths and revisions persisted. |
| UA-4 | Per-concept mastery: `student_concept_mastery` table (unique per user+concept) updated by diagnostic answers and step outcomes via evidence-based deterministic update (`mastery += lr*(signal-mastery)`, evidence-count confidence). | DECIDED | Extends existing topic-level mastery to concept level; feeds tutor context and path sequencing. |
| UA-5 | AI tutor context enriched: `build_tutor_context` adds diagnosed level, confidence, missing prerequisites, weaknesses, misconceptions, active learning path + next step + rationale, and weak/mastered concept lists to the existing student context block. Privacy-minimised (no email/account id sent to provider). | DECIDED | Tutor now understands domain, diagnosed level, current path, current concept, previous mistakes, and mastery history. No paid provider introduced. |
| UA-6 | API contracts: `GET/POST /domains[*]` (catalog + honest coverage), `POST /diagnostic/session`, `POST /diagnostic/session/{id}/answer`, `GET /diagnostic/session/{id}/result`, `GET /diagnostic/result?domain_key=`, `POST /learning-paths`, `GET /learning-paths/{id}`, `GET /learning-paths/{id}/next-step`, `POST /learning-paths/{id}/steps/{step_id}/outcome`, `GET /learning-paths/concept-mastery?domain_key=`. All student-scoped endpoints enforce ownership via `get_current_user`; cross-student access returns 404/403. | DECIDED | Clean, documented contracts for TASK 2. Backward-compatible: no existing routes modified. |
| UA-7 | Academic reference coverage reported honestly: only `crowell-mechanics` (Physics) is verified+ingested, but it is a 1-page/1-chunk test seed; all other 19 sources are `NEEDS_VERIFICATION`/`not_ingested`. No domain is marked `is_complete` unless it has verified+ingested sources with chunks AND authored concepts. Domains without authored concepts return `insufficient_content` from the diagnostic instead of fabricating a curriculum. | DECIDED | Matches the honesty requirement: incomplete domains are identified honestly rather than presented as fully supported. |
| UA-8 | Tests: `tests/test_universal_adaptive_engine.py` (9 tests) covering domain coverage honesty, diagnostic beginner/overestimating/insufficient-content, path generation, step outcome + revision, concept mastery retrieval, unknown-domain rejection, cross-user path isolation. | DECIDED | 9 passed; full backend suite remains 527 passed / 3 failed (the 3 are pre-existing baseline failures in test_academic_knowledge.py due to missing full Crowell content + course_source_links, unrelated to this task). AI subsystem: 63 passed unchanged. |


## Engineering Improvements (Phase 3–4 — this session)



| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| E-1 | Fix `retrieval.py` diversity filter: `chunk.embedding` → `chunk.chunk.embedding` on `RetrievedChunk` wrapper | DECIDED | `RetrievedChunk` wraps `MaterialChunk`; embedding access was wrong attribute level. Fixed in `retrieval.py:224,241`. |
| E-2 | Fix `retrieval.py` diversity filter: unhashable list in `seen.add()` | DECIDED | Embeddings are lists (unhashable); converted to tuples before adding to set. Also fixed `for sim_vec, _ in seen:` iteration to handle `None` embeddings. |
| E-3 | Add 17 retrieval evaluation tests (`backend/tests/test_retrieval.py`) | DECIDED | Covers BM25 keyword scoring, course scoping (no cross-course/user leakage), only-completed-materials filtering, material ID filtering, top-k limit, empty query handling. All 17 pass. |
| E-4 | Add `mode` column to `AdaptiveSession` model with Alembic migration `j7k8l9m0n1o2` | DECIDED | Mode previously stored only in `session_data` JSON; now a proper DB column. Migration applies cleanly with column-existence guard. |
| E-5 | Make `_build_adapted_explanation` mode-aware (Standard vs Pro Max) | DECIDED | Standard: concise template explanations. Pro Max: deeper, step-by-step explanations with more analysis. Verified by adaptive teaching tests. |
| E-6 | Tie comprehension questions to lesson content | DECIDED | Questions now use lesson title/content when a lesson is linked, falling back to generic topic-based questions. |
| E-7 | Add 6 adaptive teaching tests (`backend/tests/test_adaptive_teaching.py`) | DECIDED | Covers Standard mode start, Pro Max 400 when no eligible model, mode persistence, mode-based explanation differences, mastery idempotency, explanation source preservation. All 6 pass. |

---

## Task 3 — Product Completion & Bug Fixes (2026-12-10)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| T3-1 | Fix `NameError: name 'issue_type' is not defined` in `_build_adapted_explanation` (`backend/app/services/adaptive_teaching.py`) | DECIDED | The function referenced an undefined `issue_type` variable instead of the `diagnosis.issue_type` field, causing a 500 error whenever a student submitted an answer in the adaptive teaching loop. Replaced all 7 `issue_type ==` references with `diagnosis.issue_type ==`. Verified: `test_adaptive_answer_correct` and `test_adaptive_answer_incorrect` now pass. |
| T3-2 | Persist adaptive session `mode` into `session_data` (`backend/app/services/adaptive_teaching.py`) | DECIDED | `start_adaptive_session` set the `mode` column but left `session_data` as `None`, while `AdaptiveSessionRead.session_data` is the field read by the frontend and asserted by `test_adaptive_start_standard_mode_stored` (`data["session_data"]["mode"] == "standard"`). Set `session_data={"mode": mode}` at session creation. Verified: test now passes. |
| T3-3 | Security findings independently verified — no repository action required | DECIDED | `aqvera.db.bak`, `aqvera.db`, `.env`, `backend/.env`, `backend/.env.backup.*`, and `backend/.release-backup-*` are all **untracked** in git (confirmed via `git ls-files --error-unmatch`). `.gitignore` covers `*.db`, `*.bak`, `.env`, `*.env.*`, `backend/data/`, `backend/uploads/`, `backend/.release-backup-*/`, etc. Sensitive local files are preserved on disk but kept out of git. Git history rewrite is blocked per policy; sensitive data remains recoverable only from prior commit `09a6acd` and is not pushed. No credentials or PII printed or committed. |

---

## Competition-Ready Core Product Sprint — Task 4 (2026-12-10)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| C-1 | Create isolated demo database seeder `backend/scripts/seed_math_101.py` targeting `backend/demo/demo.db` | DECIDED | Creates a Math 101 — Calculus I vertical slice (course, 2 modules, 5 topics, 9 lessons, 3 assessments with 15 deterministic questions) into an isolated SQLite demo DB. Idempotent (safe as reset procedure). Never touches `backend/aqvera.db` or real user data. All content clearly identified as platform-authored demonstration material; no external academic citations claimed. |
| C-2 | Wire recommendations into frontend progress page (`frontend/src/app/progress/page.tsx`) | DECIDED | Added `/api/student/recommendations` fetching + per-course topic resolution so the "Recommended next steps" section shows mastery-grounded actions (topic, priority, reason, suggested action, link to course). Completes the "Recommend Next Step" link in the adaptive journey. Verified: `tsc --noEmit` clean, `next build` compiles all 19 routes. |
| C-3 | Demo documentation trio | DECIDED | `docs/demo/COMPETITION_DEMO_GUIDE.md` (setup/seed/run), `docs/demo/DEMO_SCENARIO.md` (8–10 min student walkthrough), `docs/product/COMPETITION_READINESS.md` (implemented/partial/planned matrix, verified test results, risks, next priorities). All claims base on verified functionality; no live-AI or academic-review claims made. |
| C-4 | Update README `Testing and Verification` + `Honest Implementation Status` | DECIDED | Replaced unverified test-count note with actual full-suite results (backend 482/2, AI 63/0, frontend clean). Marked source-grounded citations and Arabic+RTL as Working (both now have UI rendering). |
| C-5 | Stale documentation acknowledged, not fully rewritten | DEFERRED | `docs/product/FEATURE_VERIFICATION_MATRIX.md` and `docs/product/AQVERA_PRODUCT_MATURITY_AUDIT.md` are stale relative to implemented lessons/progress/assessments (they still mark these "Missing"/"Shell only"). Full rewrite deferred to avoid contradicting the authoritative per-feature registry; competition docs (C-3) carry the current honest status. |

---

## Academic Content Studio & Curriculum Intelligence — Mission 2 (2026-12-10)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| M2-1 | Additive content models only; no existing table modified | DECIDED | New `content.py` models (`LessonVersion`, `LearningObjective`, `LessonPrerequisite`, `ContentGenerationDraft`, `ContentValidationRecord`, `VisualContent`, `ContentReview`) reference existing `lessons`/`courses`/`users` tables. Additive back-reference on `Lesson.versions`. Preserves student attempts, progress, and assessment results (they link to `lesson_id`, not a version). |
| M2-2 | Versioned publishing: one `published` version per lesson; previous archived | DECIDED | `LessonVersion.state` governs visibility; publishing archives the prior published version and mirrors content onto the `Lesson` row for student-facing reads while preserving the version audit trail. |
| M2-3 | AI generation drafts are draft-first; never auto-published | DECIDED | `ContentGenerationDraft` starts `pending_review`; promotion to a published `LessonVersion` requires an explicit instructor approve→promote flow. `estimated_cost_usd=0.0`, mock provider only (zero-cost policy). No live AI key configured. |
| M2-4 | Deterministic QA validation (objective coverage, content presence, citation integrity) | DECIDED | `validate_lesson_content_deterministic` persists a `ContentValidationRecord` with pass/score/checks/findings. AI-assisted review is explicitly flagged as assistance, not accreditation. |
| M2-5 | Backend RBAC on all `/content` routes | DECIDED | Every route verifies course ownership via `_require_course_owner`. Frontend button-hiding is not treated as authorization. Verified by RBAC tests (non-owner blocked). |
| M2-6 | Frontend instructor content dashboard at `/content` | DECIDED | Server-rendered page listing owned courses with published/draft status and pending AI-draft counts; links to per-course content management. `tsc --noEmit` clean, `next build` compiles. |
| M2-7 | Migration `50265a751c02_add_content_studio_models.py` stamped at head | DECIDED | Cross-referencing FK cycle between `lesson_versions` and `content_generation_drafts` resolved by creating both tables then adding cross FKs via `op.create_foreign_key`. Alembic `current` = head. |

---

## Production-Grade Readiness & Independent Verification — Mission 3 (2026-12-10)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| S-1 | Rotate JWT `SECRET_KEY` (dev placeholder → strong random value), value not displayed/logged | DECIDED | `backend/.env` `SECRET_KEY` was `dev-secret-change-in-production`. Rotated to `secrets.token_hex(32)`. Invalidates existing sessions (JWT re-signed). Security incident remediation. |
| S-2 | Fix refresh-token session bug (bcrypt 72-byte limit + login not creating session) | DECIDED | `create_session`/`get_session_by_refresh_hash` bcrypt-hashed full JWT refresh tokens (>72 bytes) → sessions never stored/validated → `/auth/refresh` non-functional. Added `hash_token()` (SHA-256, appropriate for high-entropy tokens), used it in both session functions, and made `login` call `create_session`. Verified by `test_login_creates_refresh_session_and_refresh_works`. |
| S-3 | Add 10 security regression tests | DECIDED | `backend/tests/test_security.py`: auth enforcement (401 on missing/invalid/wrong-type tokens), IDOR resistance (non-owner blocked from course/lesson/material/draft), session invalidation on password change, email non-enumeration on password reset, refresh-session creation. All 10 pass. |
| S-4 | Sensitive artifacts: no DB/backup/secret tracked in git; real keys in local `.env` reported to owner; git-history sensitive data blocked from rewrite | DECIDED | `git ls-files --error-unmatch` confirms `*.db`, `*.bak`, `.env*` untracked; `.gitignore` covers them. `backend/.env` holds real provider keys (owner must rotate — owner action). Commit `09a6acd` holds sensitive user data; history rewrite requires owner authorization (blocked by mission rules — no force-push/rewrite performed). No credentials printed. |
| S-5 | WCAG 2.2 AA color-contrast violations found (24 on landing page) — reported as blocker, not claimed compliant | DECIDED | axe-core `ux-accessibility.spec.ts` fails: `color-contrast` on `.text-[10px]`, `.text-[11px]`, `.text-xs`. README `Honest Implementation Status` updated to "Not met". Remediation required before any inclusive real-student trial. |
| S-6 | Real AI execution verified only via owner's untracked local credentials; not part of deliverable; clean checkout = honest unavailable | DECIDED | `test_ai_status_configured` / `test_tutor_ask_returns_answer` pass using local `.env` keys (Gemini/Groq/OpenRouter detected via `load_dotenv`). Zero-cost budget enforced (`Budget(0,0)`), paid providers blocked, mock refused in production path. Clean checkout → tutor returns honest HTTP 503. No new real API calls made (owner credentials; security unconfirmed). |
| S-7 | Auth investigation: registration & sign-in work; logout returned HTTP 500 | DECIDED | Registration (201, persisted), sign-in (200, access+refresh tokens), wrong-password (401), duplicate-email (400), profile (200), protected-route-without-token (401), and refresh (200) all verified against the real backend + SQLite DB (`backend/aqvera.db`) via direct HTTP, Next.js proxy, and real browser forms (Playwright). The sole auth defect was `POST /auth/logout` returning 500: `verify_password` (bcrypt) was applied to `refresh_token_hash`, which is a SHA-256 hash (`hash_token`), raising `ValueError: Invalid salt`. Fixed by comparing `hash_token(token) == stored_hash` → logout now returns 204. `demo-student@aqvera.local` does NOT exist in the DB (only `demo@aqvera.edu`); per mission rules it was not registered. |
| S-8 | Google OAuth added as additional provider behind feature flag | DECIDED | Custom FastAPI auth remains the identity provider (not Supabase). Google sign-in implemented behind `GOOGLE_OAUTH_ENABLED`/`GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET`, disabled by default (no real credentials — none invented, none committed). Backend verifies Google ID tokens (signature, issuer, audience, expiry, email_verified) via `google-auth`, uses Google `sub` as provider identity, links via new `oauth_accounts` table (Alembic `b7c8d9e0f1a2`), issues the same AQVERA access/refresh token contract, handles email-account collisions without silently linking. Frontend renders "Continue with Google" only when `GET /auth/google/config` reports enabled. Cannot be end-to-end tested without real Google credentials (owner action). Status: setup pending. |

---

## AI Systems Studio Domain — Mission (2026-12-13)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| AS-1 | New domain key `ai_systems` added to domain catalog, academic registry, and tool registry | DECIDED | Follows existing domain registration pattern (`domain_service.py`, `academic_registry.py`, `tools/registry.py`). Domain label "AI Systems" distinguishes from ML domain (model training vs. AI engineering). |
| AS-2 | 40 deterministic AI engineering tools (20 Core, 10 Advanced, 10 Expert) in `backend/app/tools/domains/ai_systems.py` | DECIDED | Tools use real deterministic calculations (numpy/sklearn/sentence-transformers): token estimation, cosine similarity, vector search, retrieval metrics (precision@K, recall@K, MRR, nDCG), cost calculations, chunking strategies. Provider-dependent tools (LLM playground, agent execution) are clearly labeled educational simulators; no fake AI capabilities claimed. |
| AS-3 | Frontend workspace layout `AISystemsStudio.tsx` + 5 sub-components following Chemistry/Physics domain patterns | DECIDED | Mirrors `MolecularLaboratory.tsx` structure: hero grid, experiment panel, learning paths, adaptive assessment, formula library, AiTutorPane integration. AI color tokens (`ai`, `ai-deep`, `ai-light`, `ai-grid`, `ai-muted`, `neural`, `neural-light`) added to `tailwind.config.js`. New icons (`NeuralNodeIcon`, `ConnectionIcon`, `BrainCircuitIcon`, `ChipIcon`, `RobotIcon`) added to `Icons.tsx`; `ai_systems` mapped in `SECTION_ICONS`. |
| AS-4 | Backend test count updated from 320 to 360 (320 existing + 40 AI Systems tools) | DECIDED | `test_tools.py` and `test_tool_execution.py` updated to reflect new tool count and per-domain distribution (ai_systems: 20 core, 10 advanced, 10 expert). All 377 tests pass. |
| AS-5 | No AI provider credentials exposed to frontend; provider-dependent tools report honest unavailable state | DECIDED | Follows existing security rule: no provider API keys to frontend. LLM Playground and similar tools are labeled as educational simulators with no real provider call made. |
| AS-6 | Frontend `tsc --noEmit`, `eslint`, `next build` all pass clean | DECIDED | Verified production build succeeds without errors. |

---

## Unified Educational Architecture — Mission (2026-12-13)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| EA-1 | Reusable component system built in `frontend/src/components/` with `Edu*` prefix | DECIDED | 14 components: `EduDomainHeader`, `EduDomainNavigation`, `EduLearningPathCard`, `EduCourseCard`, `EduCourseGrid`, `EduCourseFilters`, `EduCourseDetailsHeader`, `EduCourseCurriculum`, `EduModuleAccordion`, `EduLessonNavigation`, `EduLearningProgress`, `EduAssessmentEntry`, `EduResourceList`, `EduEmptyState`. All follow existing component patterns (Tailwind, `cn` utility, shared icon set). |
| EA-2 | New routes added without replacing existing ones | DECIDED | `/learn/[domain]/paths` (Learning Paths Listing), `/learn/[domain]/paths/[pathId]` (Learning Path Details), `/courses/[id]/workspace` (Course Learning Workspace). Existing routes preserved: `/learn/[domain]`, `/learn/[domain]/path`, `/courses/[id]`, `/courses/[id]/lessons/[lessonId]`. |
| EA-3 | Domain Overview page (`/learn/[domain]`) enhanced with EduDomainHeader + EduDomainNavigation + course discovery | DECIDED | Preserves diagnostic entry point while adding learning paths discovery, course discovery, and domain status indicator. Biology uses existing `BioDiscoveryStudio` workspace for domain-specific identity. |
| EA-4 | Content-agnostic structure — no fake academic content created | DECIDED | Empty states used where no real content exists (no courses, no paths, no lessons). No Biology curriculum invented or populated. Next phase will populate actual content. |
| EA-5 | Backend test count unchanged — no new backend endpoints added | DECIDED | Frontend uses existing API endpoints (`/api/domains`, `/api/diagnostic/*`, `/api/learning-paths/*`, `/api/courses/*`). Learning paths tracked via sessionStorage (consistent with existing `BioDiscoveryStudio` pattern). No fake APIs or mock persistence. |
| EA-6 | Frontend `tsc --noEmit`, `eslint`, `next build` all pass clean | DECIDED | Verified production build succeeds. All new routes generate correctly: `/courses/[id]/workspace`, `/learn/[domain]/paths`, `/learn/[domain]/paths/[pathId]`. |

---

## Academic Content Architecture Proposal — TASK-01 (2026-12-17)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| AC-1 | Academic content hierarchy: Domain → Track/Specialization → Course → Module → Topic → Lesson → Learning Objective → Concept/Skill → Assessment → Academic Source/Reference | PROPOSED | Provides one consistent 10-level educational hierarchy. Distinguishes entities that are currently conflated (e.g., Track vs. Module; Concept vs. LearningObjective). Documented in `docs/architecture/ACADEMIC_CONTENT_ARCHITECTURE_PROPOSAL.md` Section 4. |
| AC-2 | New additive root directory `academic-content/` for curated platform content | PROPOSED | Separates curated platform courses from student-owned uploads. YAML metadata + Markdown narrative + JSON Schema validation. Documented in proposal Section 5. Not implemented pending architecture review. |
| AC-3 | Domain catalog reconciliation required | OPEN | Four competing domain catalogs exist with inconsistent keys (`frontend/src/lib/sections.ts`, `backend/app/services/domain_service.py`, `backend/app/services/academic_registry.py`, `frontend/src/lib/types.ts`). Requires user input on preferred canonical keys. |
| AC-4 | Track/Specialization entity required | OPEN | No `Track` entity exists in DB, API, schemas, or frontend. Needed between Domain and Course in the hierarchy. Requires new `tracks` table and `courses.track_id` FK (future migration). |
| AC-5 | Track database migration deferred | DEFERRED | Depends on PostgreSQL provisioning decision. Additive only; no existing tables modified. |
| AC-6 | Learning Objective ↔ Concept mapping table required | OPEN | Two unjoined hierarchies exist: course authoring (`courses → modules → topics → lessons`) vs. adaptive concept graph (`academic_domains → subjects → concepts → concept_prerequisites`). A mapping table is needed to join them. |
| AC-7 | Two learning-objective representations need unification | OPEN | `learning_objectives` (Content Studio, `backend/app/models/content.py`) vs. `Concept.description` (adaptive engine, `backend/app/models/adaptive_learning.py`). No single source of truth. |
| AC-8 | `Course.subject_domain` is a free-text string with no FK | DECIDED (observed) | `backend/app/models/course.py:36` — nullable `String(100)`, no foreign key to any domain catalog. Frontend filters by string match which breaks when keys differ between frontend and backend catalogs. |
| AC-9 | All 22 academic domains are "UI ONLY" | DECIDED (observed) | Per `FEATURE_REGISTRY.md` DOM summary: 0 of 22 have real domain functionality. Only `crowell-mechanics` (Physics) is verified+ingested (1-page test seed). |
| AC-10 | File-based content is additive; existing DB/student data preserved | DECIDED | The `academic-content/` directory and publishing pipeline are additive. No existing table, column, or row is modified. Student progress, enrollments, and assessment history remain safe. |
| AC-11 | No implementation of proposed architecture without review | DECIDED | All AC-1 through AC-9 decisions are PROPOSED/OPEN/DEFERRED. No code, migration, database model, API contract, frontend component, or styling change was made as part of TASK-01. |

---

## Central Academic Catalog Implementation — TASK-03 (2026-12-17)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| CT-1 | `tracks` table added to database (additive, no existing tables modified) | DECIDED | Track entity is part of ADR-01 (DECIDED hierarchy). File-based canonical source (ADR-02) is PROPOSED, not DECIDED, so Track lives in DB. Migration `k3l4m5n6o7p8_add_tracks_table.py` is fully reversible. |
| CT-2 | `Track` model in `backend/app/models/adaptive_learning.py` with `AcademicDomain.tracks` relationship | DECIDED | Follows existing model patterns (Mapped/mapped_column, ForeignKey with CASCADE, `__table_args__` UniqueConstraint). Back-populates to `AcademicDomain.tracks`. |
| CT-3 | 7 Programming tracks seeded via `_TRACK_SEEDS` in `domain_service.py` | DECIDED | Computer Science Fundamentals, Frontend Development, Backend Development, Database Systems, Android Development, iOS Development, Cross-Platform Mobile Development. Idempotent seed (existing rows never overwritten). Other domains have no tracks (no fabrication). |
| CT-4 | Track API endpoints: `GET /domains/{domain_key}/tracks` and `GET /domains/{domain_key}/tracks/{track_key}` | DECIDED | Follows existing API patterns in `domains.py`. Returns 404 for unknown domain or track. Seeds catalog on each request (idempotent). |
| CT-5 | Track schemas in `backend/app/schemas/domain.py`: `TrackRead`, `TrackCreate`, `TrackUpdate`, `TrackWithCourses`, `DomainWithTracks` | DECIDED | Follows existing Pydantic v1 patterns with `from_attributes = True` where needed. |
| CT-6 | Frontend consumes tracks from `/api/domains/{key}/tracks` API | DECIDED | ADR-04 (frontend from yaml) is PROPOSED, not DECIDED. Frontend already consumes domains from `/api/domains`. Track types added to `types.ts`; API methods added to `api.ts`. |
| CT-7 | Domain landing page (`/learn/[domain]`) shows tracks section | DECIDED | Displays tracks with status badges, difficulty, estimated hours, and links to `/learn/[domain]/tracks/{key}`. Loading/empty/error states handled. No fake course counts. |
| CT-8 | `sections.ts` kept as-is (not removed) | DECIDED | ADR-04 is PROPOSED, not DECIDED. Removing `sections.ts` would break 6 frontend files that import it. Can be revisited when ADR-04 is approved. |
| CT-9 | No `track_id` FK on `courses` table yet | DECIDED | ADR-06 is PROPOSED, not DECIDED. `subject_domain` kept for backward compatibility. Can be added when ADR-06 is approved. |
| CT-10 | 15 catalog integrity tests in `backend/tests/test_catalog.py` | DECIDED | Covers domain uniqueness, track uniqueness/ordering, API 404s, referential integrity, status validity, domain+track consistency. All 15 pass. Existing tests (auth_flow, courses, content_studio) still pass (77 total). Frontend `tsc --noEmit` passes (exit 0), ESLint 0 errors/102 warnings (unchanged). |

---

## Course Catalog Implementation — TASK-04 (2026-12-17)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| CC-1 | `track_id` (nullable FK to tracks) and `domain_key` (denormalized String) added to `courses` table | DECIDED | Implements ADR-06 which was PROPOSED. Additive columns — no existing data modified. `track_id` enables course→track relationship; `domain_key` enables discovery queries without joining through tracks. Migration `m9n0o1p2q3r4_add_track_domain_to_courses.py` is fully reversible. |
| CC-2 | `Track.courses` relationship added to `adaptive_learning.py`; `Course.track` relationship added to `course.py` | DECIDED | Bidirectional relationship using string references to avoid circular imports. Follows existing model patterns. |
| CC-3 | `is_archived` added to `CourseCreate` schema | DECIDED | Required for test to set archived state at course creation time. `CourseUpdate` already had this field. |
| CC-4 | Course service: `list_published_courses_by_domain()`, `list_published_courses_by_track()`, `get_track_by_key()`, `get_domain_by_key()` | DECIDED | Follows existing service patterns. Returns only published, non-archived courses for student-facing endpoints. |
| CC-5 | Course API: `GET /courses/domains/{domain_key}/courses` and `GET /courses/tracks/{domain_key}/{track_key}/courses` | DECIDED | Both return 404 for unknown domain/track. Follow existing pagination pattern (skip/limit). |
| CC-6 | Frontend: `track_id`, `domain_key` added to `Course` type in `types.ts` | DECIDED | Keeps frontend types consistent with backend API responses. |
| CC-7 | Frontend: `listCoursesByDomain()`, `listCoursesByTrack()` API methods added to `api.ts` | DECIDED | Uses existing `apiFetch` pattern. Frontend URL matches backend route pattern. |
| CC-8 | Frontend: Discover page shows track filter when a domain is selected; courses filterable by domain or track | DECIDED | Track filter only appears when a domain is selected. Filter uses `domain_key` (denormalized) or `subject_domain` for domain matching, and `track_id` for track matching. Loading/empty/error states preserved. |
| CC-9 | 11 new course catalog integrity tests added to `backend/tests/test_catalog.py` | DECIDED | Covers course fields, domain key validation, public catalog visibility (published only), domain/track filtering, track 404 handling, course detail track info, ownership preservation, unpublished exclusion. All 11 pass alongside existing 15 track tests (26 total). Existing tests (auth_flow, courses, content_studio) still pass (64 total regression). Frontend `tsc --noEmit` passes (exit 0), ESLint 0 errors/102 warnings (unchanged). |



## Task 13 — Interactive Programming Simulations & Algorithm Visualization Engine (this session)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| SIM-1 | New reusable TypeScript simulation engine at `frontend/src/lib/simulation/` (`types.ts`, `engine.ts`, `registry.ts`) with strongly typed simulation contracts, deterministic state transitions, snapshots, reset, and reproducible execution. Simulation logic is fully separated from React presentation and contains no React dependency so it is independently testable. | DECIDED | The engine owns a pre-computed, deterministic sequence of frames per input; play/pause/step-forward/step-backward/reset/goToStep navigate snapshots; speed clamps to [100, 2000] ms; replaying the same input yields identical frames. |
| SIM-2 | 7 data-structure simulations registered: array, stack, queue, singly linked list, binary tree (level-order), binary search tree, graph. Each parses student input, validates invalid input with honest error frames, and emits one frame per operation showing the affected element(s). | DECIDED | Covers the required data structures. Operations map cleanly to frames (push/pop/insert/delete/set; enqueue/dequeue; insert/delete/reverse/append/prepend; add-node/remove-node/add-edge/remove-edge; BST insert/delete via inorder successor). |
| SIM-3 | 11 algorithm visualizations registered: linear search, binary search, bubble sort, selection sort, insertion sort, merge sort, quick sort, BFS, DFS, Dijkstra's shortest path, recursion trace (factorial/Fibonacci). Each shows actual intermediate state changes (compares, swaps, shifts, settle order, distances, call stack) not just the final result. | DECIDED | Meets the requirement to show the algorithm's actual state changes step by step, with complexity (time/space) reported per simulation. |
| SIM-4 | Student controls: Play, Pause, Step forward, Step backward, Reset, Speed selector, and input editing with a Load button. Keyboard shortcuts: Space (play/pause), ArrowRight/Left (step), Home (reset), Escape (pause). Deterministic and consistent when paused, resumed, or reset. | DECIDED | All required controls provided; keyboard support per accessibility policy; reduced-motion respected (`motion-reduce:transition-none`). |
| SIM-5 | React workspace at `frontend/src/app/learn/[domain]/workspace/programming/simulations/` with a discovery page (grouped by data structure vs. algorithm), a player with per-simulation SVG/Canvas viewers (array bars, stack/queue, linked list, binary tree, BST, graph), step info (operation, step counter, complexity), and a "Simulations" card added to the Programming workspace learning activities. | DECIDED | Integrates into the existing Programming student experience; reuses Shell, PageHeader, Button, Alert, Badge, and Icons; follows the AQVERA design system (ink/baby-blue/orange palette, Inter/Crimson Text, spacing scale, focus rings). |
| SIM-6 | Reuses existing deterministic backend tools PRG-21 through PRG-30 (`sort_visualizer`, `graph_traversal`, `dijkstra`, `binary_search_trace`, `linked_list_ops`, `stack_queue`, `hash_table_sim`, `recursion_trace`, `knapsack_dp`, `graph_analyzer`) as the conceptual model base; the frontend engine runs locally without a backend or paid AI provider. No existing tools were modified, deleted, or duplicated. No student code is executed on the server. | DECIDED | Satisfies existing-tool integration and the zero-paid-provider local-work requirement. |
| SIM-7 | Tests: custom Node test harness (no vitest/jest installed) at `frontend/src/lib/simulation/__tests__/` covering engine state transitions, algorithm correctness, snapshot navigation, play/pause/reset, edge cases, invalid input, and deterministic replay across all 18 simulations. 74/74 pass. Frontend `tsc --noEmit` reports no errors in new files; ESLint 0 errors on new files. | DECIDED | Working simulations with real deterministic state transitions and passing tests, per the completion standard. |


## Task 14 — Interactive Coding Workspace / Web IDE & AI IDE Context Integration (this session)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| IDE-1 | New IDE library at `frontend/src/lib/ide/` (`types.ts`, `languages.ts`, `workspace.ts`, `context.ts`, `index.ts`) with typed contracts for files, workspace, editor state, diagnostics, and the IDE Context Bridge. Pure TypeScript, no React, independently testable. | DECIDED | Keeps the context bridge and workspace logic free of UI/framework coupling so authorization, redaction, and payload limits are verifiable by unit tests. |
| IDE-2 | 9 languages supported: Python, JavaScript, TypeScript, C++, Java, Rust, SQL, HTML, CSS. Extension-based language detection, per-language starter samples, and a regex-based syntax highlighter (no Monaco/CodeMirror dependency added, per "do not add unnecessary dependencies"). | DECIDED | Meets initial language support without introducing external editor packages; the custom dual-layer textarea editor provides real editing (undo/redo, cursor, line numbers, syntax highlighting). |
| IDE-3 | IDE workspace: multi-file editor tabs, active-file management, dirty-state tracking, unsaved-buffer preservation when switching files, create/rename/delete (with confirmation), folders, line/column indicators, read-only when unauthenticated, dark theme consistent with AQVERA, keyboard handling (Tab=spaces). | DECIDED | Satisfies the multi-file editor experience and "do not silently discard student changes" requirement; buffers are persisted in React state and written to the workspace file object on every change. |
| IDE-4 | IDE Context Bridge: `buildIDEContext` / `buildContextFromEditorState` produce a strongly typed `IDEContext` (active file = unsaved buffer, cursor, selection, open files, diagnostics, execution output, related files, task context). Secret redaction (API keys, AWS keys, tokens, passwords, private keys), workspace-relative-only paths, restricted-path exclusion (node_modules, .env, secrets, credentials, keys, lockfiles, .git), per-file and total payload caps (32 KiB/file, 64 KiB total), diagnostics capped at 20, and a context-inspection panel so students can see what will be shared. | DECIDED | Directly implements the controlled context bridge: minimum relevant context, authorized workspace only, honest redaction, size limits, and student visibility into the shared payload. |
| IDE-5 | `api.ts` `tutorAsk` extended with an `ide_context` field; the IDE composes a typed `IDEContextRequest` and transmits the real `IDEContext` to the AI generation path when a provider is configured. If no provider, the IDE remains functional and reports AI unavailability honestly; no fake AI responses. | DECIDED | Connects the bridge to the existing Programming AI Tutor without bypassing auth/academic-grounding; preserves existing tutor behavior for non-Programming domains. |
| IDE-6 | TASK 13 simulation integration: an IDE side panel launches TASK 13 simulations (bubble sort, binary search, BFS, Dijkstra) in a new tab; simulation logic is not duplicated and simulation state is preserved in its own view. | DECIDED | Reuses TASK 13 `simulationRegistry`/SimPlayer via routing; no duplication of simulation logic. |
| IDE-7 | Execution sandbox explicitly NOT implemented (belongs to TASK 15). A "Run" affordance is not faked; the IDE reports that execution arrives in TASK 15 and no untrusted code is executed in FastAPI, Next.js, or the browser. | DECIDED | Honors the security boundary and TASK ownership. |
| IDE-8 | Tests: 33 tests across workspace, context bridge, and languages covering file/project management, multiple open files, unsaved-buffer preservation, active-file switching, cursor/selection tracking, IDE context construction, authorization/path safety, payload-size limits, secret redaction, cross-file isolation, and language detection/highlighting. 33/33 pass. TASK 13 tests still pass (74/74). `tsc --noEmit` reports no errors in new files; ESLint reports 0 errors/0 warnings on new files. | DECIDED | Working IDE with real multi-file editing and passing tests, per the completion standard. |

---

## Task 15 — Rust Compilation, Execution Orchestration & Secure Sandbox Engine (this session)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| T15-1 | Dedicated Rust execution service at `rust-execution-service/` — separate crate from Next.js and FastAPI layers. Axum HTTP server + Tokio async runtime. Control plane only: orchestrates sandbox creation/termination, never executes student code in its own process. | DECIDED | Keeps execution infrastructure isolated from application layers. Axum + Tokio provide async job processing with structured logging (tracing) and typed error handling (thiserror). |
| T15-2 | Strongly typed request/response contracts in `src/contracts.rs` (JobStatus enum, SubmitExecutionRequest/Response, JobRecord, CompilationResult, ExecutionResult, Diagnostic, LanguageCapability, CapabilityRegistryResponse, HealthResponse, ReadinessResponse). | DECIDED | Shared contract surface between FastAPI, Rust service, and frontend via JSON. JobStatus uses SCREAMING_SNAKE_CASE serialization matching lifecycle states. |
| T15-3 | Job lifecycle state machine: ACCEPTED → QUEUED → STARTING → COMPILING → RUNNING → terminal (SUCCEEDED/FAILED/TIMED_OUT/CANCELLED/REJECTED). Thread-safe JobStore with owner-based access control; cross-student retrieval returns None. | DECIDED | Reliable lifecycle with idempotent submission, per-user and global concurrency limits via semaphores, bounded queue, and owner-enforced job isolation. |
| T15-4 | Language adapter registry in `src/languages.rs` with fixed command templates (no shell concatenation), version-pinned images (python:3.14-slim, node:22-alpine, gcc:13, eclipse-temurin:21-jdk, rust:1.80-slim), diagnostic patterns, and resource limits per language. SQL/HTML/CSS marked non-executable (preview/restricted DB only). | DECIDED | Fixed allowlisted executables and argument arrays; placeholders substituted with pre-validated paths only. Unavailable runtimes report `unavailable` rather than pretending to execute. |
| T15-5 | Docker sandbox adapter in `src/sandbox/docker.rs` implementing the `SandboxRuntime` trait: non-root user (65534:65534), `--network none`, `--read-only`, `--tmpfs /tmp:rw,noexec,nosuid`, `--cap-drop ALL`, `--security-opt no-new-privileges`, `--memory`, `--cpus`, `--pids-limit`, timeout enforcement, output truncation, `--rm` auto-cleanup, explicit `docker rm -f` on abnormal termination. No Docker socket mount, no host mounts, no student-controlled images/flags/paths/env. | DECIDED | All required sandbox restrictions applied at the container runtime level. Docker's actual isolation guarantees documented; remaining kernel/runtime risks explicitly catalogued. `DisabledSandbox` fail-closed fallback when daemon unavailable. |
| T15-6 | SandboxRuntime trait abstraction in `src/sandbox/mod.rs` with `DisabledSandbox` fallback. Designed so gVisor or microVM backends can be added later by implementing the trait. No claim of hardened isolation — Docker explicitly documented as NOT a production security boundary. | DECIDED | Enables future stronger isolation without rewriting the orchestrator. Honest about Docker's limitations (shared kernel, side-channels, daemon attack surface). |
| T15-7 | FastAPI integration: new `/executions` router (`backend/app/api/execution.py`), `ExecutionJob` model (`backend/app/models/execution.py`), Pydantic schemas (`backend/app/schemas/execution.py`), service layer (`backend/app/services/execution.py`). Router registered in `main.py`. Alembic migration `a7b8c9d0e1f2_add_execution_jobs_table.py`. | DECIDED | FastAPI owns auth, authorization, workspace ownership, quotas, and public API contracts. Rust service owns orchestration. Service-to-service auth via scoped bearer token (never exposed to frontend). |
| T15-8 | Frontend IDE integration: execution API client methods in `api.ts`; language selector, Run/Stop buttons, status badge, exit code, structured diagnostics (file:line:column), stdout/stderr panels, honest states (runtime unavailable, queued, running, timed out, rejected, sandbox unavailable). Run button disabled for non-executable languages (SQL/HTML/CSS) and unauthenticated users. Execution output never overwrites unsaved editor buffer. | DECIDED | Connects TASK 14 IDE to the execution workflow. Cross-student authorization enforced server-side via owner-scoped queries. |
| T15-9 | Database: `execution_jobs` table persists minimal metadata (owner_id, language, entry_file, status, timestamps, exit_code, stdout/stderr references, diagnostics, resource_usage, retention_expires_at). Source code and output NOT permanently stored here; 7-day retention default. | DECIDED | Minimum necessary persistence with explicit retention policy. Owner-scoped queries enforce cross-student protection. |
| T15-10 | Unit tests in `rust-execution-service/tests/` (contracts, job lifecycle, language registry, path validation) — pure logic, no Docker required. Integration/sandbox tests gated behind capability detection (skipped when Docker daemon unavailable). | DECIDED | Unit tests verify job state machine, owner isolation, idempotency, language config, and path traversal rejection. Docker-dependent tests cannot run without a daemon. |
| T15-11 | Environment limitations: Rust toolchain NOT installed (rustc/cargo unavailable), Docker daemon NOT running. Execution disabled (fail closed) in this environment. Exact missing capabilities documented in `rust-execution-service/docs/WINDOWS_SETUP.md` and `SANDBOX_LIMITATIONS.md`. | DECIDED | Cannot install system software without approval. No silent fallback to host execution. Service reports runtimes as unavailable until Rust + Docker are provisioned. |

---

## Task 15 Revision — Python-Based Execution Orchestration & Docker Sandbox (this session)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| T15R-1 | Removed the separate Rust execution orchestrator (`rust-execution-service/` source preserved, not deleted). Execution is now orchestrated by a Python/Docker manager inside the existing FastAPI backend. | DECIDED | Simpler, maintainable architecture: FastAPI manages the workflow, Docker isolates student code, no second service or cross-process HTTP to a Rust orchestrator. Old Rust source kept for rollback/reference; no active dependency on it remains. |
| T15R-2 | Replaced `backend/app/services/execution.py` `ExecutionServiceClient` (HTTP to Rust) with `ExecutionManager` using the official `docker` Python SDK (==7.1.0). Added `docker==7.1.0` to `requirements.txt`. | DECIDED | All compilation/execution runs in isolated Docker containers; student code never executes in the FastAPI process. |
| T15R-3 | Added Docker sandbox configuration to `app/core/config.py` (Settings fields): pinned images per language, fixed command templates, non-root user (65534:65534), `network=none`, read-only rootfs, `cap-drop ALL`, `no-new-privileges`, tmpfs workspace, memory/CPU/pids limits, output/input size limits, concurrency limits, retention. | DECIDED | All required sandbox restrictions applied at the container runtime level. No Docker socket mount, no host mounts, no student-controlled images/flags/paths/env vars, no secrets passed. |
| T15R-4 | FastAPI `/executions` router (`backend/app/api/execution.py`) now delegates to the local `ExecutionManager` instead of an HTTP client. Contracts (schemas) preserved; frontend integration unchanged (calls FastAPI, not Docker/Rust directly). | DECIDED | Preserves existing API contracts and frontend IDE integration. Authentication, authorization, and ownership checks enforced server-side. |
| T15R-5 | `ExecutionJob` model and `a7b8c9d0e1f2_add_execution_jobs_table.py` migration retained unchanged (minimal metadata, owner-scoped, 7-day retention). Docstrings updated to remove Rust references. | DECIDED | No destructive schema changes; existing persistence reused. |
| T15R-6 | Added `backend/tests/test_execution_manager.py` (28 unit tests, mocked Docker — no daemon required) and `backend/tests/test_execution_docker.py` (5 integration tests, skipped when Docker daemon unavailable). | DECIDED | Unit tests verify validation, job lifecycle, ownership, command building, diagnostics parsing, cancellation, and cleanup. Real Docker execution is explicitly blocked until the daemon runs. |
| T15R-7 | Docker is NOT treated as a fully hardened production sandbox. Documented remaining kernel/runtime risks (shared kernel, side-channels, daemon attack surface, no hardware-enforced isolation). Fail-closed when daemon unavailable or images missing; no silent host fallback. | DECIDED | Honest about Docker's actual isolation guarantees; gVisor/Kata/microVM noted as future stronger-backend options only if actually configured and verified. |

---

## Course Click & AI Tutor Integration Fix (2026-12-20)

| ID | Decision | Status | Rationale |
|----|----------|--------|-----------|
| CC-FX-1 | Root cause: `EduCourseCard` and `DiscoveryCourseCard` only wrapped the `<h3>` title in `<Link href="/courses/:id">`; the rest of the card area was not clickable, so clicking anywhere except the title did nothing. | DECIDED | Confirmed by code inspection. Dashboard "Continue learning" cards already wrapped the full card in a Link and worked correctly, proving the pattern. |
| CC-FX-2 | Fix: Wrap the entire inner content of `EduCourseCard` and `DiscoveryCourseCard` in `<Link href={`/courses/${course.id}`} className="block min-w-0">` so every part of the card navigates to the course page using the real Course ID. | DECIDED | Preserves existing design tokens, hover states, and component structure. No redesign, no duplicate pages, no fake data. All courses in library, discover, and dashboard now open on any click. |
| CC-FX-3 | Fix: `courses/[id]/lessons/[lessonId]/page.tsx` was broken (`apiFetch` undefined, `currentLessonIndex` undefined, `lesson` state never set). Rewrote using `useAuth().apiFetch`, proper lesson state, prev/next navigation, enrollment, mark-complete, and loading/error/empty states. | DECIDED | Lesson page now loads real course/lesson data from `/api/courses/:id/lessons/:lessonId`, supports navigating between lessons, marking complete, and honest error states. No fake content. |
| CC-FX-4 | Fix: `courses/[id]/page.tsx` had no AI Tutor integration. Added `AiTutorPane` section bound to `courseId={course.id}`, `domainKey={course.subject_domain}`, `domainLabel={section.label}`, `topic={course.title}` so the tutor knows the course, domain, and topic. | DECIDED | Reuses existing `AiTutorPane` component and `/ai/tutor/ask` endpoint which already accept `course_id` and `lesson_id`. No new backend needed. AI unavailable states are shown honestly when no provider is configured. |
| CC-FX-5 | Start Learning / Continue Learning buttons verified working: `EduCourseDetailsHeader` wires `onEnroll` → `POST /api/courses/enrollments` then redirects to first lesson; `onContinue` → `router.push(/courses/:id/lessons/:firstLessonId)`. | DECIDED | No changes needed; buttons were already correctly wired. |
| CC-FX-6 | Backend-Frontend connection verified: all API endpoints used by course pages (`/api/courses`, `/api/courses/:id`, `/api/courses/:id/modules`, `/api/courses/:id/lessons`, `/api/courses/:id/progress`, `/api/courses/enrollments`, `/ai/tutor/ask`) exist in backend `courses.py`, `tutor.py`, `chat.py` and are called via `apiFetch` from `useAuth`. | DECIDED | No API or database changes required. Authentication enforced via `get_current_user` on all protected routes. |



