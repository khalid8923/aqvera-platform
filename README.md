# AQVERA — Academic Quality Verification & Adaptive Reasoning Assistant

**An AI-powered adaptive learning platform that turns a student's own course materials into a structured, personalized academic experience — with a multimodal AI professor, grounded answers, and evidence-based mastery tracking.**

[![Status](https://img.shields.io/badge/status-active%20development-orange)](#current-implementation-status)
[![Backend](https://img.shields.io/badge/backend-FastAPI%20%2B%20SQLAlchemy-009688)](#technology-stack)
[![Frontend](https://img.shields.io/badge/frontend-Next.js%20%2B%20TypeScript-black)](#technology-stack)
[![Tests](https://img.shields.io/badge/tests-97%20passing-brightgreen)](#testing)

> **AQVERA is not a generic AI chatbot.** It is a learning platform where the product owns the pedagogy: curated curricula provide structure, uploaded academic materials provide evidence, a deterministic adaptive engine decides what to study next, and AI models supply teaching capability on top of that foundation.

---

## Table of Contents

- [The Problem](#the-problem)
- [The Solution](#the-solution)
- [Core Features](#core-features)
- [How the Platform Works](#how-the-platform-works)
- [AI Architecture](#ai-architecture)
- [Knowledge Infrastructure and Curriculum Model](#knowledge-infrastructure-and-curriculum-model)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Testing](#testing)
- [Current Implementation Status](#current-implementation-status)
- [Roadmap](#roadmap)
- [Security](#security)
- [Contributing](#contributing)
- [License](#license)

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

1. **Bring your curriculum.** Create courses and organize them into topics.
2. **Upload your materials.** PDF, DOCX, PPTX, and text files are parsed page by page and chunked with source metadata.
3. **Study with grounding.** The tutor retrieves relevant chunks and returns answers attributed to the student's own material — never silently inventing sources.
4. **Practice and measure.** Notes, SM-2 flashcards, assessments, and deterministic grading produce evidence.
5. **Adapt deliberately.** A deterministic engine updates topic mastery from real assessment evidence; the AI never rewrites the learner model on its own.

The result is a platform that behaves like a **personal AI professor with a syllabus**, not a chat window with a study prompt.

## Core Features

### Implemented

| Area | Capability |
|------|-----------|
| **Authentication** | Registration, login, JWT access + refresh tokens, logout, password change, password reset requests, email verification flow, session listing and revocation |
| **Courses** | Full CRUD, ownership isolation, archiving, topic organization |
| **Materials** | Upload (PDF/DOCX/PPTX/TXT), page-aware text extraction, chunking with page/section metadata, background processing jobs, upload status polling, keyword search across chunks |
| **AI Tutor** | Course-aware tutor endpoint with retrieval of material chunks, source references, and an honest "not configured" state when no provider key exists |
| **Chat** | Persistent conversations and messages, per-course conversation context |
| **Notes** | Notes, notebooks, tags, pinning, course/topic linking |
| **Flashcards** | Decks, cards, deterministic SM-2 spaced repetition, lapse tracking, review history |
| **Assessments** | MCQ, true/false, short-answer and essay questions; attempts; deterministic objective grading; confidence capture |
| **Progress** | Evidence-based topic mastery with a deterministic learning-rate update |
| **Frontend** | Next.js application with landing, auth, dashboard, onboarding, sections explorer, course library, course workspace, chat, resources, notes, flashcards, assessments, progress and settings |

### Partially Implemented

- Source-grounded citation **rendering** in the UI (retrieval and page metadata exist; presentation is incomplete).
- Frontend search UIs for materials, notes, and cross-course search (backend endpoints exist).
- Timed assessments and mock-exam mode (backend fields supported; frontend timer not built).
- Answer review screens and confidence UI.
- Multi-provider AI routing (routing, fallbacks, and contract tests exist; no live key is configured in this repository).
- Adaptive teaching-level selection (deterministic mastery input exists; no live AI integration).

### Planned

- Semantic retrieval with embeddings and a vector store (pgvector).
- Live multimodal teaching: voice input/output, image understanding, generated diagrams.
- Diagnostic knowledge assessment and exam-readiness reporting.
- AI-generated flashcards, quizzes, and practice exercises under academic review.
- Curriculum authoring with a formal academic-review workflow for AI-proposed units.
- PostgreSQL, Redis-backed job queue, and S3-compatible object storage for production deployment.
- Full WCAG 2.2 AA remediation for remaining target-size and spacing findings.

## How the Platform Works

```
Student
  │
  ├─ creates a course ──► topics ──► uploads materials
  │                                        │
  │                                        ▼
  │                             extract → chunk → index
  │                                        │
  ├─ asks the tutor ──► retrieve chunks ───┘
  │                        │
  │                        ▼
  │                  grounded answer + sources
  │
  ├─ studies with notes and SM-2 flashcards
  │
  ├─ takes assessments ──► deterministic grading
  │                              │
  │                              ▼
  └──────────────────────► topic mastery update
                                 │
                                 ▼
                         next learning step
```

**Ownership boundaries are enforced at every layer.** Courses, materials, conversations, notes, decks, assessments, and mastery records are scoped to the authenticated owner, and unauthenticated requests receive `401` — there is no development-user fallback.

## AI Architecture

The `ai/` package is an independent subsystem between the application and external model providers.

| Layer | Responsibility |
|-------|---------------|
| **Provider adapters** | OpenAI-compatible, Anthropic, Google Gemini, and a deterministic mock provider behind one interface |
| **Credential manager** | Reads provider keys from environment variables; never serializes or returns secret values |
| **Model registry & routing** | Capability metadata, task policies, provider selection, fallback chains |
| **Orchestration** | Structured task execution with output validation and typed task contracts |
| **Tutoring** | Course-aware, material-grounded tutoring |
| **Retrieval / RAG** | Chunk retrieval, context construction, source attribution (keyword-based today; embeddings planned) |
| **Adaptive learning** | Deterministic mastery estimation and recommendations |
| **Assessment** | Question handling, objective evaluation, grading rules |
| **Multimodal** | Interfaces for image, audio, and video capabilities |
| **Cost control** | Budgets, spending ceilings, throttling, graceful degradation |
| **Monitoring & evaluation** | Latency, token usage, cost accounting, output evaluation |
| **Security** | Prompt-injection defenses, credential isolation, untrusted-content handling |

**Design principle:** AI models provide capability, never authority. Teaching methodology, assessment rules, mastery, and adaptation remain platform-controlled and testable.

> **No AI provider key is configured in this repository.** Providers report `NOT CONFIGURED`, and AI-dependent features degrade to an explicit unavailable state rather than fabricating output. All adapter and orchestration tests use mocks; the test suite makes no paid API calls.

## Knowledge Infrastructure and Curriculum Model

AQVERA separates **what is taught** from **how it is taught**:

- **Curriculum layer** — domains → sections → subjects → courses → modules → topics → subtopics → learning objectives. Curricula are structured, versioned data, not free-form prompts.
- **Content layer** — uploaded materials are untrusted evidence. They are extracted page by page, chunked with provenance, and never treated as instructions.
- **Teaching layer** — a versioned, provider-independent methodology defines explanation strategies, scaffolding, assessment patterns, and academic output contracts.
- **Learner model** — mastery is stored per topic and updated only from recorded evidence (assessment answers, review outcomes), using deterministic rules.
- **Domain profiles** — each academic domain can define notation, notation rendering, and pedagogy-specific rules. The architecture is universal; the initial pilot direction is **Computer Science → AI & Data Science → Machine Learning**.

Today, 22 academic sections exist in the interface as navigation scaffolding. **They are not yet backed by real domain profiles or domain-specific curricula.**

## Technology Stack

Derived from the actual repository:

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
    end

    subgraph AI["AI subsystem — ai/"]
        ORCH["Orchestration & validation"]
        ROUTE["Routing · fallbacks · registry"]
        CRED["Credential manager<br/>env-only secrets"]
        RAG["Retrieval / RAG<br/>chunks + provenance"]
        ADAPT["Adaptive learning<br/>deterministic mastery"]
        EVAL["Assessment · cost · monitoring · security"]
    end

    subgraph INFRA["Infrastructure"]
        DB[("SQLite now<br/>PostgreSQL planned")]
        FS[("Local file storage now<br/>S3-compatible planned")]
    end

    subgraph PROVIDERS["External AI providers (optional)"]
        P1["OpenAI-compatible"]
        P2["Anthropic"]
        P3["Google Gemini"]
        PM["Mock provider (tests)"]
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

The architecture is a **modular monolith**: one deployable backend with explicit module boundaries. Microservices, Kubernetes, and event-driven infrastructure are intentionally deferred until a demonstrated requirement exists.

## Project Structure

```
aqvera-platform/
├── ai/                         # Independent AI subsystem
│   ├── providers/              # OpenAI-compatible, Anthropic, Gemini, mock
│   ├── routing/                # Model registry routing, policies, fallbacks
│   ├── orchestration/          # Task execution, contracts, validation
│   ├── registry/               # Capability and model metadata
│   ├── credentials/            # Env-based credential management
│   ├── docs/                   # AI architecture and provider research
│   ├── tests/                  # Mock-based contract tests (46)
│   ├── adaptive_learning.py    # Deterministic mastery and recommendations
│   ├── assessment.py           # Assessment logic
│   ├── tutoring.py             # Tutoring workflows
│   ├── rag.py / retrieval.py   # Retrieval and context construction
│   ├── cost_control.py         # Budgets and throttling
│   ├── monitoring.py           # Usage and latency accounting
│   ├── security.py             # Prompt-injection defenses
│   └── multimodal.py           # Multimodal interfaces
├── backend/
│   ├── app/
│   │   ├── api/                # auth, courses, materials, chat, tutor, study
│   │   ├── core/               # config, security, dependencies
│   │   ├── db/                 # session/engine
│   │   ├── models/             # SQLAlchemy models
│   │   ├── schemas/            # Pydantic contracts
│   │   ├── services/           # business logic
│   │   └── main.py             # FastAPI application
│   ├── migrations/             # Alembic migrations
│   ├── tests/                  # Backend tests (51)
│   ├── .env.example            # Safe template — placeholders only
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── src/app/                # Next.js App Router pages
│   ├── src/components/         # Shell, navigation, dialogs, auth context
│   ├── src/lib/                # Shared client utilities
│   ├── tests/                  # Playwright E2E and accessibility specs
│   └── package.json
├── design-system/aqvera/       # Approved design system and page rules
├── docs/
│   ├── product/                # Vision, requirements, MVP scope
│   ├── architecture/           # System, AI, data, security architecture
│   ├── academic/               # Teaching methodology, adaptive learning, assessment
│   ├── engineering/            # Roadmap, testing, deployment, limitations
│   └── ux/                     # Journeys, state matrix, accessibility, responsive rules
├── artifacts/                  # Implementation reports and feature registry
├── AGENTS.md                   # Engineering rules for AI agents
├── DECISION_LOG.md             # Architectural decisions and status
└── PROJECT_CONTEXT.md
```

## Getting Started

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

Create your local environment file and generate a signing key:

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env

python -c "import secrets; print(secrets.token_hex(32))"
```

Put the generated value into `SECRET_KEY` in `backend/.env`. Never commit that file.

Apply migrations (optional on a fresh database — tables are also created on startup) and run the API:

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

### 4. AI provider (optional)

Without a provider key, the platform still runs; AI-dependent endpoints report an explicit **not configured** state. To enable live AI features, set one of the provider keys documented in `backend/.env.example`:

```dotenv
AQVERA_OPENAI_COMPATIBLE_API_KEY=
AQVERA_OPENAI_COMPATIBLE_ENDPOINT=https://api.openai.com/v1
# or
AQVERA_ANTHROPIC_API_KEY=
AQVERA_ANTHROPIC_ENDPOINT=https://api.anthropic.com
```

Provider spending limits should also be configured in the provider's own dashboard. AQVERA's local cost controls are estimates, not a financial guarantee.

## Environment Variables

All variables live in `backend/.env` (created from `backend/.env.example`). **No real values are committed.**

| Variable | Default | Purpose |
|----------|---------|---------|
| `APP_NAME` | `AQVERA` | Application name |
| `APP_ENV` | `development` | Environment label |
| `DEBUG` | `true` | Debug mode |
| `HOST` | `127.0.0.1` | API bind host |
| `PORT` | `8000` | API port |
| `DATABASE_URL` | `sqlite:///./aqvera.db` | SQLAlchemy connection string |
| `SECRET_KEY` | *(dev placeholder)* | JWT signing key — **must be replaced** |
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
| `AQVERA_MAX_DAILY_USD` | unset | Optional local daily spend ceiling |
| `AQVERA_MAX_MONTHLY_USD` | unset | Optional local monthly spend ceiling |

Email and AI credentials are optional. When absent, the corresponding features report `not_configured` instead of pretending to succeed.

## Testing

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

Current verified state: **51 backend tests and 46 AI tests pass (97 total).** The AI suite uses mocks and makes no paid provider requests. Playwright coverage exists for core journeys, accessibility, and visual audit; some accessibility `target-size` findings remain open (see [Current Implementation Status](#current-implementation-status)).

## Current Implementation Status

AQVERA is in **active development**. The core academic workflow is functional; many advanced capabilities are specified but not implemented.

**Verified by automated tests:** authentication and authorization, course management, material upload/processing/retrieval, notes, flashcards with SM-2 scheduling, assessments with deterministic grading, and topic mastery.

**Implemented but AI-dependent:** the tutor endpoint works end-to-end with retrieval and a mock provider; with no live key it returns an explicit unavailable state.

**UI scaffolding only:** the 22 academic sections are navigation cards without domain-specific curricula or domain engines.

| Area | Status |
|------|--------|
| Core student journey (auth → course → upload → process → tutor → study) | ✅ Working, integration-tested |
| Notes, notebooks, tags | ✅ Working |
| Flashcards and SM-2 spaced repetition | ✅ Working |
| Assessments and deterministic objective grading | ✅ Working |
| Topic mastery from evidence | ✅ Working |
| Source-grounded tutor | 🟡 Partial (retrieval + mock provider; no live key) |
| Semantic/vector retrieval | ❌ Planned |
| Voice, image, diagram teaching | ❌ Planned |
| AI-generated study content with academic review | ❌ Planned |
| Domain-specific curricula and profiles | ❌ Planned (navigation only) |
| PostgreSQL / Redis / S3 production infrastructure | ❌ Planned |
| Full WCAG 2.2 AA compliance | 🟡 Partial (known target-size findings) |

The authoritative, per-feature breakdown is maintained in [`artifacts/full-transformation/FEATURE_REGISTRY.md`](artifacts/full-transformation/FEATURE_REGISTRY.md): 8 working, 21 partial, and 107 not implemented or UI-only at the time of that audit.

## Roadmap

1. **Grounding and retrieval** — embeddings, vector store, reranking, complete citation rendering.
2. **Adaptive pathway** — diagnostic assessment, prerequisite graph, personalized next-step sequencing.
3. **Teaching depth** — Socratic mode, misconception detection, worked examples, step-by-step solutions.
4. **Content generation with academic review** — AI-proposed units require human approval before entering the curriculum.
5. **Multimodal classroom** — voice study mode, lecture transcription, image and diagram understanding.
6. **Production hardening** — PostgreSQL, Redis workers, object storage, observability, deployment strategy.
7. **Academic quality program** — representative evaluation sets, rubric-based grading, provider-independent benchmarks.
8. **Accessibility and localization** — complete WCAG 2.2 AA pass, Arabic/English presentation.

Detailed phase definitions live in [`docs/engineering/IMPLEMENTATION_ROADMAP.md`](docs/engineering/IMPLEMENTATION_ROADMAP.md).

## Security

This repository is treated as **public by default**:

- **No secrets are committed.** `.env` files, databases, uploads, keys, certificates, logs, and service-account files are excluded by `.gitignore`. Only `backend/.env.example` with placeholders is tracked.
- **No credentials in history.** The repository history was audited with Gitleaks and a manual review of tracked files, databases, uploads, and configuration.
- **Uploaded documents are untrusted input.** Instructions inside materials must never override system policy.
- **AI output is validated** against structured contracts before use.
- **Least data to providers.** PII sent to external AI providers should be minimized.
- **Production secrets** must come from a secrets manager or environment injection — never from source control. Replace `SECRET_KEY` before any deployment.

If you discover a vulnerability, please **do not open a public issue with exploit details**. Contact the maintainer privately through the GitHub profile associated with this repository.

## Contributing

Contributions are welcome through GitHub issues and pull requests.

1. Fork the repository and create a focused branch.
2. Follow the conventions in [`AGENTS.md`](AGENTS.md) and the architecture decisions in [`DECISION_LOG.md`](DECISION_LOG.md).
3. Preserve existing API contracts, module boundaries, and the approved design system.
4. Add or update tests. **Never claim tests passed without running them.**
5. Keep secrets out of code, tests, fixtures, screenshots, and documentation.
6. Open a pull request describing what changed, what was tested, and what remains incomplete.

Large architectural changes should be proposed as an issue first. Features described as "planned" must not be presented as working in documentation or pull requests.

## License

No open-source license has been granted for this repository. All rights are reserved by the author. The source is published for transparency, review, and collaboration; redistribution or commercial use requires explicit written permission.
