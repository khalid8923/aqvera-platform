# AQVERA — Academic Quality Verification & Adaptive Reasoning Assistant

**An AI-powered adaptive learning platform that turns a student's own course materials into a structured, personalized academic experience — with grounded AI tutoring, evidence-based mastery tracking, and deterministic assessment.**

[![Status](https://img.shields.io/badge/status-active%20development-orange)](#current-implementation-status)
[![Backend](https://img.shields.io/badge/backend-FastAPI%20%2B%20SQLAlchemy-009688)](#technology-stack)
[![Frontend](https://img.shields.io/badge/frontend-Next.js%20%2B%20TypeScript-black)](#technology-stack)

> **AQVERA is not a generic AI chatbot.** It is a learning platform where the product owns the pedagogy: curated curricula provide structure, uploaded academic materials provide evidence, a deterministic adaptive engine decides what to study next, and AI models supply teaching capability on top of that foundation.

---

## Table of Contents

- [The Problem](#the-problem)
- [The Solution](#the-solution)
- [The Student Learning Journey](#the-student-learning-journey)
- [Core Features](#core-features)
- [System Architecture](#system-architecture)
- [AI Architecture and Provider Strategy](#ai-architecture-and-provider-strategy)
- [Academic Grounding and RAG](#academic-grounding-and-rag)
- [Adaptive Learning Methodology](#adaptive-learning-methodology)
- [Technology Stack](#technology-stack)
- [Database Architecture](#database-architecture)
- [Testing and Verification](#testing-and-verification)
- [Installation and Local Development](#installation-and-local-development)
- [Environment Configuration](#environment-configuration)
- [Security Model](#security-model)
- [Honest Implementation Status](#honest-implementation-status)
- [Roadmap and Known Limitations](#roadmap-and-known-limitations)

---

## The Problem

Students entering higher education face a fragmented learning experience:

- **Materials are scattered** across PDFs, slides, lecture notes, and recordings, with no consistent way to study them.
- **Generic AI assistants are ungrounded.** They answer fluently but cannot cite the student's own course material, cannot be trusted for assessment, and do not know the syllabus.
- **Study tools are disconnected.** Notes, flashcards, quizzes, and progress tracking live in separate applications with separate data.
- **Personalization is superficial.** Most tools adapt tone, not sequence. They do not maintain a defensible model of what a learner actually knows.
- **Academic quality is unverified.** AI-generated content is rarely reviewed against a curriculum, and mastery is often asserted rather than evidenced.

## The Solution

AQVERA unifies the academic workflow around a **course-centric, evidence-driven learning loop**:

1. **Bring your curriculum.** Create courses and organize them into topics and lessons.
2. **Upload your materials.** PDF, DOCX, PPTX, and text files are parsed page by page and chunked with source metadata.
3. **Study with grounding.** The tutor retrieves relevant chunks and returns answers attributed to the student's own material — never silently inventing sources.
4. **Practice and measure.** Notes, SM-2 flashcards, assessments, and deterministic grading produce evidence.
5. **Adapt deliberately.** A deterministic engine updates topic mastery from real assessment evidence; the AI never rewrites the learner model on its own.

The result is a platform that behaves like a **personal AI professor with a syllabus**, not a chat window with a study prompt.

## The Student Learning Journey

```
Register → Login → Onboarding → Browse Catalog → Enroll → Open Course
                                              ↓
                                    Study Lesson ←──┐
                                              ↓     │
                                    Ask AI Tutor ←──┘
                                              ↓
                                    View Grounded Sources
                                              ↓
                                    Solve Exercise
                                              ↓
                                    Submit Assessment
                                              ↓
                                    Receive Diagnosis
                                              ↓
                                    Adapted Teaching
                                              ↓
                                    Update Mastery
                                              ↓
                                    Next Recommendation
                                              ↓
                                    Resume Learning
```

Student data persists across re-logins and page refreshes. All data is scoped to the authenticated user — no cross-user data access.

## Core Features

### Implemented and Verified

| Area | Capability |
|------|-----------|
| **Authentication** | Registration, login, JWT access + refresh tokens, logout, password change, password reset requests, email verification flow, session listing and revocation |
| **Courses** | Full CRUD, ownership isolation, archiving, topic organization, publish/unpublish, public catalog |
| **Materials** | Upload (PDF/DOCX/PPTX/TXT), page-aware text extraction, chunking with page/section metadata, background processing jobs, upload status polling, keyword search across chunks |
| **AI Tutor** | Course-aware tutor endpoint with retrieval of material chunks, source references, honest "not configured" state when no provider key exists |
| **Chat** | Persistent conversations and messages, per-course conversation context |
| **Notes** | Notes, notebooks, tags, pinning, course/topic linking |
| **Flashcards** | Decks, cards, deterministic SM-2 spaced repetition, lapse tracking, review history |
| **Assessments** | MCQ, true/false, short-answer and essay questions; attempts; deterministic objective grading; confidence capture |
| **Progress** | Evidence-based topic mastery with deterministic learning-rate update |
| **Frontend** | Next.js application with landing, auth, dashboard, onboarding, course library, course workspace, chat, resources, notes, flashcards, assessments, progress, settings |
| **Arabic + RTL** | Full EN/AR translations with RTL layout support for onboarding, settings, adaptive teaching |

### Partially Implemented

- **Source-grounded citation rendering in the UI** — retrieval and page metadata exist; presentation is incomplete.
- **Frontend search UIs** for materials, notes, and cross-course search (backend endpoints exist).
- **Timed assessments and mock-exam mode** — backend fields supported; frontend timer not built.
- **Answer review screens and confidence UI** — not built.
- **Multi-provider AI routing** — routing, fallbacks, and contract tests exist; no live key is configured in the repository.
- **Adaptive teaching-level selection** — deterministic mastery input exists; Standard mode functional, Pro Max mode validated but requires eligible model.

### Planned (Not Implemented)

- Semantic retrieval with embeddings and a vector store (pgvector).
- Live multimodal teaching: voice input/output, image understanding, generated diagrams.
- Diagnostic knowledge assessment and exam-readiness reporting.
- AI-generated flashcards, quizzes, and practice exercises under academic review.
- Curriculum authoring with a formal academic-review workflow for AI-proposed units.
- PostgreSQL, Redis-backed job queue, and S3-compatible object storage for production deployment.
- Full WCAG 2.2 AA remediation for remaining target-size and spacing findings.

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Client — Next.js / React / TypeScript"]
        UI["Pages: Dashboard · Courses · Workspace · Tutor · Notes · Flashcards · Assessments · Progress"]
    end

    subgraph API["Backend — FastAPI (modular monolith)"]
        AUTH["Auth module<br/>JWT · bcrypt · sessions"]
        COURSE["Course module<br/>courses · topics · ownership"]
        MAT["Materials module<br/>upload · extract · chunk · search"]
        STUDY["Study module<br/>notes · flashcards · assessments · mastery"]
        CHAT["Chat module<br/>conversations · messages"]
        TUTOR["Tutor module<br/>course-aware Q&A"]
        ADAPT["Adaptive module<br/>teach → test → diagnose → adapt → track"]
        TOOLS["Tools module<br/>240 deterministic academic tools"]
    end

    subgraph AI["AI subsystem — ai/"]
        ORCH["Orchestration & validation"]
        ROUTE["Model router · task policies · fallbacks"]
        CRED["Credential manager<br/>env-only secrets, never serialized"]
        RAG["Retrieval / RAG<br/>BM25 keyword retrieval + provenance"]
        MASTERY["Deterministic mastery<br/>evidence-based updates"]
        EVAL["Assessment · cost · monitoring · security"]
    end

    subgraph INFRA["Infrastructure"]
        DB[("SQLite (dev)<br/>PostgreSQL (planned)")]
        FS[("Local file storage (dev)<br/>Supabase Storage (planned)")]
    end

    subgraph PROVIDERS["External AI providers (optional)"]
        P1["OpenAI-compatible"]
        P2["Anthropic"]
        P3["Google Gemini"]
        PM["Mock provider (tests only)"]
    end

    UI -->|"HTTPS / JSON"| API
    AUTH --> DB
    COURSE --> DB
    MAT --> DB
    MAT --> FS
    STUDY --> DB
    CHAT --> DB
    TUTOR --> ORCH
    ORCH --> ROUTE
    ROUTE --> CRED
    ORCH --> RAG
    RAG --> DB
    ORCH --> EVAL
    ADAPT --> DB
    ROUTE --> P1
    ROUTE --> P2
    ROUTE --> P3
    ROUTE --> PM
```

The architecture is a **modular monolith**: one deployable backend with explicit module boundaries. Microservices, Kubernetes, and event-driven infrastructure are intentionally deferred.

## AI Architecture and Provider Strategy

The `ai/` package is an independent subsystem between the application and external model providers.

| Layer | Responsibility |
|-------|---------------|
| **Provider adapters** | OpenAI-compatible, Anthropic, Google Gemini, and a deterministic mock provider behind one interface |
| **Credential manager** | Reads provider keys from environment variables; never serializes or returns secret values |
| **Model registry & routing** | Capability metadata, task policies, provider selection, fallback chains, free-tier constraints |
| **Orchestration** | Structured task execution with output validation and typed task contracts |
| **Tutoring** | Course-aware, material-grounded tutoring |
| **Retrieval / RAG** | BM25 keyword-based chunk retrieval, source attribution (embeddings planned) |
| **Adaptive learning** | Deterministic mastery estimation and recommendations |
| **Assessment** | Question handling, objective evaluation, grading rules |
| **Multimodal** | Interfaces for image, audio, and video capabilities (not implemented) |
| **Cost control** | Budgets, spending ceilings, throttling, graceful degradation |
| **Monitoring & evaluation** | Latency, token usage, cost accounting, output evaluation |
| **Security** | Prompt-injection defenses, credential isolation, untrusted-content handling |

**Design principle:** AI models provide capability, never authority. Teaching methodology, assessment rules, mastery, and adaptation remain platform-controlled and testable.

**Zero-cost policy:** No paid API calls, no auto-billing, no credit purchases. When free quota is exhausted, the platform tries another verified free provider. If none are available, it returns an honest "unavailable" response rather than simulating functionality.

**Live AI status:** No live AI provider key is configured in the repository. The tutor endpoint reports `not_configured` and degrades to an explicit unavailable state. All adapter and orchestration tests use mocks; the test suite makes no paid API calls.

## Academic Grounding and RAG

AQVERA separates **what is taught** from **how it is taught**:

- **Curriculum layer** — domains → sections → subjects → courses → modules → topics → subtopics → learning objectives. Structured, versioned data, not free-form prompts.
- **Content layer** — uploaded materials are untrusted evidence. Extracted page by page, chunked with provenance, never treated as instructions.
- **Teaching layer** — versioned, provider-independent methodology defines explanation strategies, scaffolding, assessment patterns, and academic output contracts.
- **Learner model** — mastery stored per topic and updated only from recorded evidence (assessment answers, review outcomes) using deterministic rules.

**Retrieval strategy:** BM25 keyword-based retrieval over material chunks with page/section metadata. Semantic/embedding-based retrieval is planned but not implemented. The system does not claim hybrid retrieval when only BM25 is active.

**Citation integrity:** Answers cite retrieved material chunks with page and section references. No fabricated sources. Unsupported answers are explicitly marked as unavailable.

## Adaptive Learning Methodology

The adaptive teaching loop follows a state machine:

**UNDERSTAND → TEACH → TEST → DIAGNOSE → ADAPT → REASSESS → TRACK**

- **Standard mode:** Uses the standard eligible model, lesson content, and retrieval results. Generates comprehension questions tied to lesson objectives. Interprets errors and provides adapted explanations.
- **Pro Max mode:** Requires an eligible model validated through `pro_max_chat_model()`. Provides deeper explanation, larger error analysis, and more specialized instructional reformulation. Honest 400 response when no eligible model exists — never silently falls back to a paid provider.

**Mastery integrity:**
- Evidence-based updates only (no AI-assigned mastery)
- No duplicate attempts on retries (idempotent via `mastery_recorded` flag)
- No fabricated mastery
- No mastery update when grading is undetermined
- Immutable assessment evidence (corrections are new records)
- Transaction consistency
- Ownership enforced for all session and assessment data

**Objective grading (deterministic):**
- MCQ: exact match
- True/False: exact match
- Numerical: absolute + relative tolerance
- Short answer: structured rubric (correct/partial/undetermined; missing key → undetermined, never incorrect)
- Essay: rubric-based evaluation with undetermined state for insufficient evidence

## Technology Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | Next.js 16.4 (App Router), React 19.3, TypeScript 5, Tailwind CSS 4.3 |
| **Backend** | Python 3.14, FastAPI 0.141, Uvicorn, Pydantic v2, pydantic-settings |
| **ORM / DB** | SQLAlchemy 2.1, Alembic migrations, SQLite (development; PostgreSQL planned) |
| **Auth** | JWT HS256 (`python-jose`), bcrypt password hashing |
| **Document processing** | pypdf, python-docx, python-pptx, in-process background threads |
| **AI** | Custom provider abstraction; OpenAI-compatible, Anthropic, Gemini adapters; mock provider for tests |
| **Testing** | pytest (backend and AI), Playwright + axe-core (E2E and accessibility) |
| **Tooling** | ESLint, TypeScript compiler, npm |

## Database Architecture

**Development:** SQLite via SQLAlchemy 2.x with Alembic migrations.

**Production target:** PostgreSQL (Supabase) via `DATABASE_URL` environment variable. Connection pooling (`pool_size=10`, `max_overflow=20`, `pool_pre_ping`) configured for PostgreSQL dialect.

**Key tables:**
- `users` — authentication profiles (email, password_hash, full_name)
- `courses` — user-owned courses with publish flag
- `topics` / `lessons` — course content organization
- `enrollments` / `lesson_progress` — student progress tracking
* `uploaded_materials` / `material_chunks` — file uploads and extracted text
- `conversations` / `messages` — chat history
- `notes` / `notebooks` / `tags` — study notes
- `flashcard_decks` / `flashcards` — SM-2 spaced repetition
- `assessments` / `assessment_questions` / `assessment_attempts` / `assessment_answers` — assessments and grading
- `topic_mastery` — evidence-based mastery tracking
- `adaptive_sessions` / `comprehension_questions` / `diagnosis_results` — adaptive teaching state
- `student_profiles` / `onboarding_records` — onboarding and preferences
- `academic_sources` / `source_pages` / `source_chunks` — verified academic sources

## Testing and Verification

```bash
# Backend
cd backend
python -m pytest -q

# AI subsystem
cd ..
python -m pytest ai/tests -q

# Frontend E2E / accessibility (requires the app running)
cd frontend
npx playwright install
npx playwright test
```

**Most recent full-suite results (2026-12-10):**
- Backend: `python -m pytest` → 506 passed, 2 failed. The 2 failures are pre-existing
  environmental material-processing failures (TestClient + daemon-worker timing),
  present before this sprint and not regressions. Includes 14 new Content Studio
  tests and 10 new security regression tests.
- AI subsystem: `python -m pytest ai/tests` → 63 passed, 0 failed.
- Frontend: `tsc --noEmit` → clean; `next build` → compiles all routes including `/content`.
- ESLint: 0 errors (3 pre-existing warnings in `onboarding/page.tsx`, unrelated to this sprint).
- Alembic: `alembic current` = `alembic heads` (migrations up to date).
- Playwright E2E: `student-journey.spec.ts` passes (complete journey). `core-journeys.spec.ts`
  signed-in page tests fail due to test-assertion mismatch against the fresh-user
  onboarding state (not app bugs). `ux-accessibility.spec.ts` fails: 24 color-contrast
  violations (WCAG 2.2 AA not met — see docs/readiness/ACCESSIBILITY_REPORT.md).

**Test count reconciliation:** The authoritative counts are the executed results above.
Older documents (`FINAL_DELIVERY_REPORT.md`: 97 total; `FINAL_HANDOFF.md`: 461 backend) and
the README badge (97 passing) are stale and should not be used. Test files present:
13 backend test files (506 test cases), 3 AI test files (63 test cases), 14 Playwright E2E
spec files. Individual test case counts within E2E files have not been independently counted.

**Test principles:**
- All adapter and orchestration tests use mocks; no paid provider requests
- Authentication and authorization tested with ownership isolation
- Data ownership and cross-user isolation verified
- Database migration tests verify additive-only migrations
- Rate-limit and budget tests verify zero-cost policy enforcement

## Installation and Local Development

### Prerequisites

- **Python 3.12+** (verified on 3.14)
- **Node.js 20+** and npm
- Git

### 1. Clone

```bash
git clone https://github.com/khalid8923/aqvera-platform.git
cd aqvera-platform
```

### 2. Backend

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

Create your local environment file:

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

**Important:** `backend/.env` is gitignored and must never be committed. Generate a strong `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_hex(32))>
```

Apply migrations and run the API:

```bash
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API health: <http://127.0.0.1:8000/health>
- OpenAPI docs: <http://127.0.0.1:8000/docs>

### 3. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:3000>. Next.js rewrites `/api/*` and `/ai/*` to `http://127.0.0.1:8000`.

### 4. AI Provider (Optional)

Without a provider key, the platform runs but AI-dependent endpoints report an explicit `not_configured` state. To enable live AI features, set one of the provider keys documented in `backend/.env.example`:

```dotenv
AQVERA_OPENAI_COMPATIBLE_API_KEY=
AQVERA_OPENAI_COMPATIBLE_ENDPOINT=https://api.openai.com/v1
# or
AQVERA_ANTHROPIC_API_KEY=
AQVERA_ANTHROPIC_ENDPOINT=https://api.anthropic.com
```

Provider spending limits should also be configured in the provider's own dashboard. AQVERA's local cost controls are estimates, not a financial guarantee.

## Environment Configuration

All variables live in `backend/.env` (created from `backend/.env.example`). **No real values are committed to the repository.**

| Variable | Default | Purpose |
|----------|---------|---------|
| `APP_NAME` | `AQVERA` | Application name |
| `APP_ENV` | `development` | Environment label |
| `DEBUG` | `true` | Debug mode |
| `HOST` | `127.0.0.1` | API bind host |
| `PORT` | `8000` | API port |
| `DATABASE_URL` | `sqlite:///./aqvera.db` | SQLAlchemy connection string |
| `SECRET_KEY` | *(dev placeholder)* | JWT signing key — **must be replaced** before production |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | Allowed browser origins |
| `SMTP_HOST` / `SMTP_PORT` | unset | SMTP server for email workflows |
| `SMTP_USER` / `SMTP_PASS` | unset | SMTP credentials — never commit |
| `SMTP_FROM` | unset | Sender address |
| `SMTP_USE_TLS` | `true` | Enable STARTTLS |
| `AQVERA_OPENAI_COMPATIBLE_API_KEY` | unset | OpenAI-compatible provider key |
| `AQVERA_OPENAI_COMPATIBLE_ENDPOINT` | unset | Provider base URL |
| `AQVERA_ANTHROPIC_API_KEY` | unset | Anthropic API key |
| `AQVERA_ANTHROPIC_ENDPOINT` | unset | Anthropic base URL |
| `SUPABASE_URL` | unset | Supabase project URL (production) |
| `SUPABASE_SERVICE_ROLE_KEY` | unset | Supabase service role key (production) |
| `SUPABASE_ANON_KEY` | unset | Supabase anon key |
| `SUPABASE_STORAGE_BUCKET` | `materials` | Storage bucket name |
| `AQVERA_MAX_DAILY_USD` | unset | Optional local daily spend ceiling |
| `AQVERA_MAX_MONTHLY_USD` | unset | Optional local monthly spend ceiling |

Email and AI credentials are optional. When absent, the corresponding features report `not_configured` instead of pretending to succeed.

## Security Model

- **Authentication:** All protected routes require a valid JWT bearer token. No development-user fallback.
- **Authorization:** All user-scoped resources (courses, materials, conversations, notes, assessments, mastery) are filtered by `user_id` at the query level.
- **Secrets:** No API keys, database files, uploads, or `.env` files are tracked in git. Only `backend/.env.example` with placeholders is committed.
- **JWT:** `SECRET_KEY` must be replaced with a strong random value before any production deployment.
- **Uploaded documents:** Treated as untrusted input. Instructions inside materials never override system policy.
- **AI output:** Validated against structured contracts before use.
- **PII minimization:** Minimal personal data sent to external AI providers.

**⚠️ Security notice:** This repository previously contained a database backup (`aqvera.db.bak`) and user upload files tracked in git on the `release/15-user-launch` branch. These have been removed from tracking but remain in git history. If you clone this repository, check out `release/15-user-launch`, and need to use the code, do not rely on any historical data. The local `backend/.env` file (if present) contains real API keys and must be rotated before any production use.

## Honest Implementation Status

| Area | Status | Notes |
|------|--------|-------|
| Core student journey (auth → course → upload → process → tutor → study) | ✅ Working | Integration-tested |
| Authentication and authorization | ✅ Working | JWT + bcrypt, ownership isolation |
| Course management | ✅ Working | Full CRUD, publish/unpublish, public catalog |
| Material upload and processing | ✅ Working | Background worker, status polling, SHA-256 dedup |
| Notes, notebooks, tags | ✅ Working | Full CRUD |
| Flashcards and SM-2 | ✅ Working | Deterministic scheduling |
| Assessments and deterministic grading | ✅ Working | MCQ, T/F, numerical, short answer, essay |
| Topic mastery from evidence | ✅ Working | Deterministic, idempotent |
| AI Tutor (mock provider) | 🟡 Partial | Retrieval + mock provider; no live key in deliverable repo; honest 503 when unconfigured |
| Source-grounded citations | ✅ Working | Backend + UI rendering (ChatMessage Evidence section, evidence panel, citation badges); live cited answers need a configured provider |
| Arabic + RTL | ✅ Working | Global LangDirection + translations for onboarding, settings, adaptive teaching |
| Pro Max adaptive mode | 🟡 Partial | Model validation implemented; requires eligible model |
| Semantic/vector retrieval | ❌ Planned | BM25 only; embeddings not configured |
| Live AI provider | ❌ Not configured | Mock provider used; no live key |
| Voice, image, diagram teaching | ❌ Planned | No multimodal provider |
| AI-generated study content | ❌ Planned | Under academic review |
| PostgreSQL / Redis / S3 | ❌ Planned | SQLite/local storage in development |
| Full WCAG 2.2 AA | ❌ Not met | axe-core: 24 color-contrast violations on landing page; remediation required |

The authoritative per-feature breakdown is maintained in [`artifacts/full-transformation/FEATURE_REGISTRY.md`](artifacts/full-transformation/FEATURE_REGISTRY.md).

## Roadmap and Known Limitations

1. **Grounding and retrieval** — embeddings, vector store, reranking, complete citation rendering.
2. **Adaptive pathway** — diagnostic assessment, prerequisite graph, personalized next-step sequencing.
3. **Teaching depth** — Socratic mode, misconception detection, worked examples, step-by-step solutions.
4. **Content generation with academic review** — AI-proposed units require human approval before entering the curriculum.
5. **Multimodal classroom** — voice study mode, lecture transcription, image and diagram understanding.
6. **Production hardening** — PostgreSQL, Redis workers, object storage, observability, deployment strategy.
7. **Academic quality program** — representative evaluation sets, rubric-based grading, provider-independent benchmarks.
8. **Accessibility and localization** — remediate WCAG 2.2 AA color-contrast findings, complete Arabic/English presentation.

**Known limitations:**
- Test count documentation previously contradictory (97 vs 461 backend tests); now reconciled in the Testing and Verification section with executed results.
- `alembic check` reports pre-existing model/migration drift unrelated to recent changes.
- Live AI provider not configured; MockProvider used for all AI-dependent features.
- No deployment has been performed; application runs locally only.
- Database backup and user upload files exist in git history (commit `09a6acd`); history cleanup not yet performed (owner-authorized rewrite required).

---

## License

No open-source license has been granted for this repository. All rights are reserved by the author. The source is published for transparency, review, and collaboration; redistribution or commercial use requires explicit written permission.