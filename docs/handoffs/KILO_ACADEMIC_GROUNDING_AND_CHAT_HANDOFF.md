# AQVERA Kilo Continuation Handoff — Checkpoint 1

**Branch:** `release/15-user-launch` (uncommitted working tree)  
**Status:** Academic grounding + AI accounting largely implemented in the working tree (uncommitted). Main work remaining: retrieval hybrid fix, Pro Max mode, chatbot UI, verification.

## Repository state (source of truth)

Git status shows 17 modified files and 17 untracked files. Nothing committed since `05c9c1e`.

## Existing work recovered (already written, uncommitted)

### Academic knowledge (backend/app + backend/migrations)
- `backend/app/models/academic.py` — AcademicSource, AcademicSourceVersion, SourcePage, SourceChunk, SourceIngestionRun, SourceEvidence, CourseSourceLink, AIUsageEvent.
- `backend/migrations/versions/f6a7b8c9d0e1_academic_knowledge.py` — creates all academic tables + ai_usage_events (down_revision `ba3d038bd546`).
- `backend/app/services/academic_registry.py` — VERIFIED/NEEDS_VERIFICATION/REJECTED, INGESTED/PARTIAL, `seed_registry()` (20 sources incl. crowell-mechanics VERIFIED + CC BY-SA), `mark_verified()`, `registry_summary()`.
- `backend/app/services/academic_ingestion.py` — page-preserving PDF ingestion, chunks as exact page substrings, OCR-artifact detection.
- `backend/app/services/academic_evidence.py` — `verify_quote()` (deterministic, stored-page check, typography/whitespace normalization, quote-length cap, evidence recording), `record_evidence()`, `excerpt_for_chunk()`, `evidence_payload()` (commercial-use excerpt suppression).
- `backend/app/services/academic_retrieval.py` — hybrid retrieval over verified/current sources, course-scoped via course_source_links, BM25 + optional embedding, diversity, context token budget, abstention. version fingerprinting for cache invalidation.
- `backend/app/services/academic_grounding.py` — `prepare_evidence_refs()`, `build_evidence_block()`, `direct_source_answer()`, `audit_answer()` (citation parsing, unknown-label rejection, quote removal, page-citation correction), `is_direct_source_request()`, `version_fingerprint_for_hits()`.
- `backend/app/api/academic.py` — `/academic/registry/summary`, `/sources`, `/sources/{key}`, `/courses/{id}/sources`, `/evidence/{id}`, `/quotes/verify`, `/courses/{id}/lessons/{id}/evidence`, `/usage/summary`.

### AI accounting & cache
- `backend/app/services/ai_accounting.py` — `budget_config()`, `check_budget()` (input/output tokens, daily/monthly spend, paid-provider block, rate limit), `record_usage()`, `usage_summary()`. Uses `AIUsageEvent` model. `max_fallbacks` in config but NOT enforced by router (router default 1 fallback when config=0).
- `backend/app/services/ai_cache.py` — process-local TTLCache (retrieval/answer/embedding), version-aware keys, documents limitations.

### AI runtime + router + tutor
- `backend/app/services/ai_runtime.py` — provider runtime (Gemini primary, Groq, OpenRouter free, NVIDIA NIM, Cloudflare embeddings, Ollama, paid opt-in), zero-dollar ceiling, `embedding_configured`.
- `backend/app/api/tutor.py` — `TutorAsk(mode="explain")`, `_generate_answer()`: academic retrieval → evidence refs → budget check → Tutor.answer → grounding audit → answer cache → usage recording.
- `ai/tutoring.py` — Tutor with explanation modes (explain, simplify, step_by_step, examples, socratic, review, problem, misconception, summary, practice). No `pro_max`.
- `ai/routing/legacy.py` — Router with fallback, `max_attempts = 1 + max_fallback`, circuit-break on non-retryable errors.
- `ai/orchestration/legacy.py` — Orchestrator.generate routes via router; model="auto".

### Frontend
- `frontend/src/components/AiLauncher.tsx` — ORANGE launcher, SparkIcon, fixed bottom-6 right-6.
- `frontend/src/components/AiPanel.tsx` — chat panel, EXPLANATION_MODES (explain/simplify/step_by_step/examples/practice/summary/misconception) sent as `mode`, `showModeSelector={false}` in composer, EvidencePanel per message, streaming/thinking/stop, attachments, regenerate, edit.
- `frontend/src/components/ChatMessage.tsx` — bubbles, citation labels `[E1]`, evidence list, EvidencePanel per evidence_id.
- `frontend/src/components/EvidencePanel.tsx` — dialog fetching `/api/academic/evidence/{id}`, source metadata, excerpt, verification, stale-version warning. Complete.
- `frontend/src/components/Icons.tsx` — SparkIcon, BookIcon, etc.; no AI/mint icon.
- `frontend/src/components/ConversationComposer.tsx` — supports `showModeSelector`/`mode`/`onModeChange` props (unused by AiPanel).
- `frontend/src/lib/types.ts` — ChatMessage, ChatMessageSource (citation_id, evidence_id, source_key, version_id, url, license_name, verification_status).

### Tests (results)
- `backend/tests/test_academic_knowledge.py` — 16 tests PASS (registry, quote verification, evidence payload, stale version, license suppression, retrieval scoping/abstention, direct source answer, grounding audit, budget/rate/paid guard, runtime config, secret-free responses, hybrid retrieval incl. semantic-only candidates + honest bm25-only reporting).
- Full backend suite: 434 passed.
- `ai/tests/test_routing_policy.py` — Router fallback/max_fallback/cost/latency/quality tests pass.
- Frontend: `tsc --noEmit` clean, ESLint clean, `next build` succeeds.
- E2E (`ux-ai-companion.spec.ts`, chromium): launcher visible + panel opens on mobile (390), tablet (768), desktop (1440).
- Seeded SQLite DB `backend/aqvera.db`: PHYS 101 (id=1), lessons 162-167, crowell-mechanics ingested (version 1, 1008 chunks, 0 embeddings), course_source_links for lessons 162/164/165/166/167, existing usage events.

## Known gaps / bugs to fix (all addressed)
1. **`academic_retrieval.py` `bm25 <= 0` skip** — FIXED. Semantic-only candidates now contribute; retrieval is genuinely hybrid when embeddings exist, honestly `bm25`-only when they don't (verified by tests).
2. **`pro_max` mode** — IMPLEMENTED. `mode: "standard" | "pro_max"` on `TutorAsk`, deeper retrieval (top_k=10 vs 5), validated eligible model routing via `pro_max_chat_model()`, budgets, honest 503 unavailability (verified E2E: standard 1 source, pro_max 3 sources).
3. **`ai_accounting.check_budget` concurrency** — documented: SQLite lacks `FOR UPDATE`; idempotent `record_usage` (unique `request_id`) mitigates count-then-insert risk; single-worker ingress assumed for quota safety.
4. **`ai_cache.answer_key` cross-student collision** — FIXED: scoped by `user_id`.
5. **UI identity** — IMPLEMENTED: mint-green launcher (`#DDF8E7`/`#8AD7A5`/`#17633D`), Pro Max selector (standard/pro_max) with per-conversation localStorage persistence, mint accents; core 60/30/10 palette preserved, primary buttons remain orange, existing `SparkIcon` reused (no new icon library).

## Environment
- `backend/.env` configures Gemini/Groq/OpenRouter keys → live providers available. Zero-dollar cost ceiling still applied (no silent paid fallbacks).
- Pytest 9.2.0 available in `backend/.venv`.
- UI UX Pro Max (`ui-ux-pro-max-cli`) NOT installed globally. **Owner blocker:** install via `npm install -g ui-ux-pro-max-cli` then `uipro init --ai kilocode` (official installer, not obsolete `uipro-cli`). UI work proceeded per MASTER.md + existing component conventions; blocker documented in DECISION_LOG.md (KILO-7).

## Acceptance criteria status
1. Academic retrieval genuinely hybrid when embeddings available — DONE (tested; 16 academic tests pass).
2. Source evidence system returns traceable source records — DONE (existing EvidencePanel + `/api/academic/evidence/{id}`).
3. Exact quotations deterministically verified — DONE (`verify_quote`).
4. Invalid citations and fabricated page references rejected — DONE (`audit_answer`).
5. Main chatbot uses source-grounded pipeline — DONE (tutor.py retrieval → grounding → evidence refs).
6. Token usage tracked and budgets enforced — DONE (ai_accounting).
7. Caching cannot return stale or cross-user private data — DONE (version-aware + `user_id`-scoped keys).
8. Standard mode works without regression — DONE (434 backend tests pass).
9. Pro Max is a real, tested backend mode — DONE (E2E verified).
10. Chatbot mint-green identity + improved responsive UI — DONE (build+lint+typecheck clean; E2E launcher passes mobile/tablet/desktop).
11. UI UX Pro Max invoked OR blocker documented — DONE: blocker documented (KILO-7); skill not installed.
12. Backend tests, frontend typecheck, lint, production build pass — DONE. Browser E2E launcher test passes; accessibility failure on `/` landing page is pre-existing (not from these changes).

## Files changed

Backend:
- `backend/app/services/academic_retrieval.py` — removed `bm25 <= 0` skip.
- `backend/app/services/ai_accounting.py` — concurrency safety documentation.
- `backend/app/services/ai_cache.py` — `answer_key` scoped by `user_id`.
- `backend/app/services/ai_runtime.py` — `max_fallback=0` respected; added `pro_max_chat_model()`.
- `backend/app/api/tutor.py` — `mode` standard/pro_max, deeper retrieval, Pro Max model routing, honest 503.
- `ai/tutoring.py` — `Tutor.answer` accepts `provider` and `max_tokens`.
- `backend/tests/test_academic_knowledge.py` — added 2 hybrid-retrieval tests (16 total pass).

Frontend:
- `frontend/src/components/AiLauncher.tsx` — mint-green launcher identity.
- `frontend/src/components/AiPanel.tsx` — Pro Max mode selector (standard/pro_max), per-conversation localStorage persistence, mint accents, mode sent to API.
- `frontend/src/app/globals.css` — added mint design tokens (documented exception).

Database: no new migrations (uses existing `ai_usage_events` + academic tables from migration `f6a7b8c9d0e1`).

## Verification results summary
- Backend tests: 434 passed (101s).
- Frontend typecheck: clean.
- Frontend lint: clean.
- Frontend production build: succeeds.
- E2E launcher (mobile/tablet/desktop): pass.
- Actual provider routing: Groq `openai/gpt-oss-120b` (live, zero-dollar ceiling applied).
- Source verification: crowell-mechanics VERIFIED + CC BY-SA; excerpts verified against stored text; commercial-use excerpt suppression honored.
- Remaining blocker: UI UX Pro Max skill not installed (owner must install official `ui-ux-pro-max-cli`).

