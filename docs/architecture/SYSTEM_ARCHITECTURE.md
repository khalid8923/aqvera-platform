# AQVERA — System Architecture

## Architectural Direction: Modular Monolith (DECIDED)

AQVERA is a modular monolith: a single deployable application with clearly separated module boundaries and well-defined dependency direction. No microservices, Kubernetes, or complex event-driven infrastructure is introduced without a demonstrated requirement. The architecture allows future extraction of modules into independent services if necessary.

## Current State vs. Target State

| Concern | Current (Phase 2) | Target (Production) |
|---------|-------------------|---------------------|
| Database | SQLite (local file) | PostgreSQL (Supabase or self-hosted) |
| Vector search | Not implemented (BM25 only) | pgvector |
| Background processing | DB-backed daemon threads | Redis + worker queue |
| Object storage | Local filesystem | Supabase Storage / S3-compatible |
| AI providers | MockProvider (tests), no live key | Configured provider (zero-cost first) |
| Deployment | Localhost (Dockerfiles provided, not deployed) | Docker Compose, self-hosted |

## High-Level Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      Client (Next.js / React)               │
│  Dashboard · Course Workspace · Tutor · Assessment · Visual │
└────────────────────┬────────────────────────────────────────┘
                     │ HTTPS / JSON (Next.js proxy /api/*)
┌────────────────────▼────────────────────────────────────────┐
│                    Backend (FastAPI)                        │
│  CORS · Exception Handling · Request Lifecycle · Health     │
└────────────────────┬────────────────────────────────────────┘
                     │
    ┌────────────────┼────────────────┬────────────────┐
    ▼                ▼                ▼                ▼
┌─────────┐    ┌─────────┐    ┌──────────┐    ┌──────────┐
│  Auth   │    │ Course  │    │ Materials│    │   Study  │
│ Module  │    │ Module  │    │ Module   │    │ Module   │
└─────────┘    └─────────┘    └──────────┘    └─────┬────┘
                                                     │
    ┌──────────────────────────────┬────────────────┼────────────────┐
    ▼                              ▼                  ▼              ▼
┌──────────┐              ┌──────────┐        ┌──────────┐  ┌──────────┐
│   Chat   │              │   Tutor  │        │ Adaptive │  │  Tools   │
│  Module  │              │  Module  │        │ Module   │  │ Module   │
└────┬─────┘              └────┬─────┘        └────┬─────┘  └────┬─────┘
     │                         │                   │            │
     ▼                         ▼                   ▼            ▼
┌──────────┐          ┌──────────────┐      ┌──────────┐  ┌──────────┐
│ Convers- │          │ AI Subsystem │      │ Sessions │  │ Tool     │
│ ations   │          │ (ai/)        │      │ Mastery  │  │ Results  │
└──────────┘          └──────┬───────┘      └──────────┘  └──────────┘
                             │
                    ┌────────┴────────┐
                    ▼                 ▼
              ┌─────────┐       ┌───────────┐
              │ Credential│       │  RAG /   │
              │ Manager   │       │ Retrieval│
              └─────────┘       └───────────┘
                             │
                    ┌────────┴────────┐
                    ▼                 ▼
              ┌──────────────────────────────┐
              │ Model Router · Task Policies │
              └──────────────────────────────┘
                             │
                    ┌────────┴────────┐
                    ▼                 ▼
              ┌─────────┐       ┌───────────┐
              │ Mock    │       │ Provider  │
              │ Provider│       │ Adapters  │
              └─────────┘       └───────────┘
```

## Module Boundaries and Dependency Direction

| Module | Responsibility | Depends On | Dependents |
|--------|---------------|------------|------------|
| Auth | JWT issuance, password hashing (bcrypt), session management, email verification, password reset | Database, Config | All modules (via `get_current_user` dependency) |
| Course | Course CRUD, ownership, archiving, publish/unpublish, modules, topics, lessons | Database | Tutor, Study, Adaptive |
| Materials | Upload, PDF/DOCX/PPTX/TXT extraction, chunking, background processing, SHA-256 dedup, status polling | Database, Local Storage | Tutor, Study |
| Study | Notes, notebooks, tags, flashcards (SM-2), assessments (MCQ/TF/numeric/short/essay), deterministic grading, topic mastery | Database | Tutor, Adaptive, Dashboard |
| Chat | Conversations, messages, conversation history | Database | Tutor, Frontend |
| Tutor | Course-aware Q&A, retrieval-augmented generation, source attribution, provider routing | AI Subsystem, Materials, Database | Frontend |
| Adaptive | Teach → Test → Diagnose → Adapt → Track state machine, Standard/Pro Max modes, idempotent mastery | Study, AI Subsystem, Database | Frontend |
| Tools | 240 deterministic academic tools across 10 domains, tool catalog, execution, result persistence | Database | Frontend, Chat |
| Agent | Floating AI agent (Ask/Navigate/Plan), command palette, action validation | Frontend, Backend APIs | Frontend |
| Voice | Batch-mode transcription and synthesis (REST only) | AI Subsystem | Frontend |
| Academic | Academic source management, verified sources, evidence grounding | Database | Tutor, Adaptive |

**Dependency rule:** Modules depend only on lower-level or peer modules via well-defined interfaces. No circular dependencies. The AI Subsystem is an infrastructure concern that business modules depend on, but it does not depend on business logic.

## AI Subsystem (`ai/`) Architecture

| Layer | Component | Responsibility |
|-------|-----------|---------------|
| Credential Manager | `ai/credentials/manager.py` | Reads provider keys from env; never serializes or returns secrets; reports configured status and last-four mask |
| Provider Adapters | `ai/providers/` | OpenAI-compatible, Anthropic, Gemini, Cloudflare, Mock |
| Model Registry | `ai/registry/model_registry.py` | Model specifications, capabilities, pricing, free-tier status |
| Task Policies | `ai/routing/task_policies.py` | Per-task routing policies (preferred models, fallback, paid/free constraints) |
| Model Router | `ai/routing/model_router.py` | Deterministic model selection with scoring and diagnostics |
| Execution Engine | `ai/orchestration/execution/engine.py` | Structured task execution with output validation |
| RAG / Retrieval | `ai/rag.py`, `ai/retrieval.py` | BM25 keyword retrieval, chunk provenance, source attribution |
| Adaptive Learning | `ai/adaptive_learning.py` | Deterministic mastery estimation |
| Assessment | `ai/assessment.py` | Question handling, objective evaluation |
| Tutoring | `ai/tutoring.py` | Course-aware tutoring workflows |
| Cost Control | `ai/cost_control.py` | Budgets, spending ceilings, throttling |
| Monitoring | `ai/monitoring.py` | Latency, token usage, cost accounting |
| Security | `ai/security.py` | Prompt-injection defenses, credential isolation |
| Multimodal | `ai/multimodal.py` | Interfaces for image/audio/video (not implemented) |

**Zero-cost policy:** No paid API calls. Free-tier constraints enforced at the router level. When no eligible free model exists, the platform returns an honest "unavailable" state.

## Database Schema (Current — SQLite)

Core tables (via SQLAlchemy 2.x + Alembic):

- `users` — id, email, password_hash, full_name, is_active, email_verified, timestamps
- `courses` — id, title, university, department, course_code, semester, description, is_archived, is_published, owner_id, timestamps
- `topics` — id, course_id, title, description, order_index, timestamps
- `lessons` — id, topic_id, title, content, content_type, order_index, is_published, timestamps
- `enrollments` — id, user_id, course_id, status, enrolled_at, completed_at, last_lesson_id, timestamps
- `lesson_progress` — id, enrollment_id, user_id, lesson_id, status, completed_at, time_spent_seconds, timestamps
- `modules` — id, course_id, title, description, order_index, estimated_hours, timestamps
- `uploaded_materials` — id, user_id, original_filename, stored_filename, storage_path, content_type, file_size_bytes, sha256, status, primary_language, course_id, timestamps
- `material_chunks` — id, material_id, user_id, chunk_index, text, section, page, word_count, timestamps
- `conversations` — id, title, course_id, owner_id, timestamps
- `messages` — id, conversation_id, role, content, sources, evidence_type, provider, model, attachments, timestamps
- `notes` — id, user_id, course_id, topic_id, notebook_id, title, content, is_pinned, is_archived, timestamps
- `notebooks` — id, user_id, name, description, parent_id, timestamps
- `tags` — id, user_id, name, color, timestamps
- `flashcard_decks` — id, user_id, course_id, topic_id, title, description, is_ai_generated, timestamps
- `flashcards` — id, deck_id, front, back, card_order, interval, repeat_count, ease_factor, next_review_at, lapses, timestamps
- `flashcard_reviews` — id, card_id, user_id, quality, reviewed_at, timestamps
- `assessments` — id, user_id, course_id, topic_id, title, description, time_limit_minutes, is_mock_exam, is_ai_generated, timestamps
- `assessment_questions` — id, assessment_id, question_type, stem, options, correct_answer, explanation, points, order_index, timestamps
- `assessment_attempts` — id, assessment_id, user_id, score, is_complete, started_at, completed_at, time_spent_seconds, timestamps
- `assessment_answers` — id, attempt_id, question_id, answer_text, is_correct, points_earned, confidence, timestamps
- `topic_mastery` — id, user_id, topic_id, estimated_mastery, confidence, evidence_count, last_interaction_at, mastery_state, timestamps
- `student_profiles` — id, user_id, education_level, country, institution_type, institution_name, faculty, department, academic_year, subjects, learning_goals, timestamps
- `onboarding_records` — id, user_id, welcome_seen, language_selected, interests_selected, first_course_created, first_material_uploaded, tutor_introduced, completed_at, timestamps
- `user_preferences` — id, user_id, language, theme, email_notifications, study_reminders, timestamps
- `adaptive_sessions` — id, user_id, course_id, lesson_id, topic_id, current_phase, current_question_id, diagnosis, adaptation_count, completed, session_data, timestamps
- `comprehension_questions` — id, session_id, assessment_question_id, question_text, question_type, options, correct_answer, rubric, points, order_index, is_ai_generated, mastery_recorded, timestamps
- `diagnosis_results` — id, session_id, question_id, answer_text, is_correct, is_partial, issue_type, explanation, recommended_action, source_grounded, attempt_id, timestamps
- `academic_sources` — id, source_key, title, authors, publisher, year, doi, url, domain, topics, language, source_type, license_name, ingestion_status, verification_status, timestamps
- `source_pages` — id, source_id, version_id, page_number, text, text_sha256, char_count, extraction_status, requires_human_verification, timestamps
- `source_chunks` — id, source_id, version_id, chunk_index, page, section, heading, text, text_sha256, word_count, extraction_status, requires_human_verification, timestamps
- `processing_jobs` — id, material_id, job_type, status, progress, failure_reason, retry_count, max_retries, idempotency_key, timestamps
- `user_sessions` — id, user_id, refresh_token_hash, user_agent, ip_address, expires_at, revoked_at, timestamps
- `password_resets` — id, user_id, token_hash, expires_at, used_at, timestamps
- `email_verifications` — id, user_id, token_hash, verified_at, expires_at, timestamps
- `tool_results` — id, tool_id, conversation_id, user_id, input, output, status, error_message, visualization_data, timestamps
- `ai_usage_events` — id, request_id, user_id, provider, model, task_type, input_tokens, output_tokens, estimated_cost_usd, timestamps
- `memory_records` — id, user_id, scope, course_id, topic_id, content, source, confidence, is_explicit, timestamps
- `misconceptions` — id, user_id, topic_id, course_id, description, evidence, confidence, suggested_remediation, status, timestamps
- `study_recommendations` — id, user_id, course_id, topic_id, type, reason, evidence, priority, suggested_action, status, timestamps
- `provider_usage` — id, user_id, provider, model, task_type, input_tokens, output_tokens, estimated_cost_usd, latency_ms, timestamps
- `teaching_preferences` — id, user_id, explanation_depth, teaching_style, response_format, language, learning_pace, difficulty, teaching_interaction, timestamps
- `note_tags` — id, note_id, tag_id, timestamps

## Data Flow: Core Workflows

### 1. Material Upload and Processing
1. Client uploads file → `POST /api/materials/upload`
2. Backend stores file locally, computes SHA-256, creates `uploaded_materials` record (status: `processing`)
3. Background worker daemon thread processes: extract text → chunk → store `material_chunks` → update status to `completed`
4. Client polls `GET /materials/{id}/status`
5. Tutor can retrieve chunks via RAG

### 2. AI Tutor Request
1. Client asks question → `POST /ai/tutor/ask` (with course_id, lesson_id, mode)
2. Backend resolves course/lesson context, retrieves relevant chunks (BM25)
3. CredentialManager checks configured provider; if none, returns `not_configured`
4. If configured, ModelRouter selects model based on task type and mode
5. Prompt constructed with retrieved chunks as evidence
6. Provider adapter generates response; output validated against structured contract
7. Response returned with source citations

### 3. Assessment and Mastery Update
1. Client submits answers → `POST /study/assessments/{id}/attempts`
2. Backend grades deterministically (MCQ/TF exact, numerical tolerance, short-answer rubric)
3. `AssessmentAttempt` and `AssessmentAnswer` records created (immutable)
4. `TopicMastery` updated via deterministic learning-rate update (idempotent via `mastery_recorded` flag)
5. Mastery state returned to client

### 4. Adaptive Teaching Session
1. Client starts session → `POST /adaptive/session` (with mode: standard/pro_max)
2. Backend creates `AdaptiveSession`, enters UNDERSTAND phase
3. TEACH: explanation generated (AI-grounded or deterministic)
4. TEST: comprehension question presented
5. DIAGNOSE: answer evaluated, diagnosis produced (correct/incorrect/partial)
6. ADAPT: adapted explanation generated if needed
7. REASSESS: follow-up question if mastery not achieved
8. TRACK: `TopicMastery` updated, session marked complete

## Failure Boundaries

| Failure | Behavior |
|---------|----------|
| AI provider unavailable | Returns `not_configured` or `unavailable`; no simulation, no paid fallback |
| Document extraction failure | Job status = `failed` with reason; retry policy; user notified |
| Database connectivity | Requests fail fast; transactions ensure no partial writes |
| Background worker interruption | Jobs have explicit status, progress, retry count, failure reason, idempotency key |
| Invalid JWT | 401 on all protected routes; no dev-user fallback |
| Cross-user access attempt | 403; ownership filtering at query level |

## Technology Mapping (Current)

| Concern | Technology |
|---------|-----------|
| Frontend | Next.js 16.4, React 19.3, TypeScript 5, Tailwind CSS 4.3 |
| Backend API | Python 3.14, FastAPI 0.141, Uvicorn |
| ORM / DB | SQLAlchemy 2.1, Alembic, SQLite |
| Auth | JWT HS256 (python-jose), bcrypt |
| Document processing | pypdf, python-docx, python-pptx, in-process daemon threads |
| AI Subsystem | Custom provider abstraction; MockProvider for tests; no live provider configured |
| Testing | pytest, Playwright + axe-core |
| Frontend tooling | ESLint, TypeScript compiler, npm |

## Deployment View

Not deployed. Dockerfiles provided for frontend and backend; `docker-compose.yml` for orchestration. Private, self-hosted target. No public URL, no hosting account created.
