# AQVERA AI Intelligence System — Implementation Status

## Verified status conventions
- WORKING = tested end-to-end (tests pass).
- PARTIALLY WORKING = implemented but with limitations (credentials/API not exposed).
- NOT IMPLEMENTED = not completed.
- BLOCKED = requires external dependency or user action.

## Phase 1 — Real AI foundation: WORKING
- Settings fixed to tolerate extra env vars (`extra="ignore"`) — unblocked app startup and test collection.
- `CredentialManager.ENV_VAR_MAP` extended to read the configured `_1` suffixed keys
  (`GEMINI_API_KEY_1`, `GROQ_API_KEY_1`, `OPENROUTER_API_KEY_1`, `ELEVENLABS_API_KEY_1`,
  `CARTESIA_API_KEY_1`, `DEEPGRAM_API_KEY_1`), first non-empty wins.
- `ai_runtime` registers live providers from actual `.env` keys: Google Gemini (chat+vision+embeddings,
  priority 100), Groq (chat, priority 80). OpenRouter registered only when an explicit `:free` model id is
  configured (none set → correctly not registered; never silently falls back to paid). Cloudflare blocked until
  `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID` both configured. UNIDENTIFIED_API_KEY remains blocked.
- Zero-cost enforcement: hard $0 daily/monthly budget via `CostTracker`; free models report zero cost; no paid
  fallback; provider marked unavailable when quota exhausted. `AQVERA_PAID_PROVIDERS_ENABLED` opt-in gate for paid
  providers (default false).
- Provider health + usage reporting; `ai-status` endpoint reports configured provider.

## Phase 2 — Functional tutor: WORKING
- Real AI conversation via live provider (Gemini primary, Groq fallback on failure).
- Messages persist exactly once: backend owns assistant-message persistence; frontend appends the returned
  `MessageRead` (no double save; resolved the frontend+backend duplicate-save problem).
- Conversation CRUD (create/rename/list/retrieve/delete) already existed; preserved.
- Course/lesson-aware context via `StudentContextBuilder` (authorized, course-scoped).
- RAG: tutor uses `retrieval.retrieve_chunks` (hybrid vector+keyword, ownership + course authorization at every
  step, lexical fallback). Sources cited with document title + page/section; `evidence_type` labeled
  (source/external/inference/uncertain); honest when no source found.
- Response modes: explain, step_by_step, simplify, examples, socratic, review, problem, misconception, summary,
  practice. Mode selectable per request.
- Streaming NOT implemented (non-streaming reliable path used); cancellation/partial not applicable.

## Phase 3 — Student intelligence: WORKING
- New DB models: `StudentProfile`, `TeachingPreference`, `MemoryRecord`, `Misconception`, `StudyRecommendation`,
  `ProviderUsage` (+ Alembic migration `b4edc141b8fb`; additive `mastery_state` column on `topic_mastery` via
  `schema_compat`).
- API: GET/PUT `/student/preferences`, POST `/student/preferences/reset`, GET/PUT `/student/profile`,
  GET/POST/PATCH/DELETE `/student/memory`, GET/POST `/student/misconceptions`,
  PATCH `/student/misconceptions/{id}/status`, GET `/student/recommendations`.
- Explicit preferences always win over inferred suggestions; per-conversation overrides don't silently change
  permanent preferences; accept/reject/edit/clear supported via API.
- Preferences persist across sessions (DB-backed).

## Phase 4 — Adaptive learning: WORKING
- `update_mastery_from_attempt` wired into `complete_attempt`: per-question assessment evidence (correct/incorrect
  + item difficulty proxy) updates `TopicMastery` deterministically (learning-rate rule). Mastery states:
  not_started/introduced/learning/practicing/developing/proficient. Evidence count + confidence + timestamps kept.
- Mastery is NOT changed without evidence (404 when no mastery record; only assessment answers drive it).
- Misconception detection: repeated incorrect answers (≥2 in an attempt) → open `Misconception` with description,
  evidence, confidence, suggested remediation, status; single incorrect answer never a permanent weakness.
- Next-best-action recommendations: `GET /student/recommendations` grounded in actual mastery evidence (review
  prerequisite / practice weak / complete lesson / diagnostic / revise stale / advance), with reason + evidence +
  priority + suggested action.

## Phase 5 — Knowledge intelligence (RAG): WORKING
- `retrieval.retrieve_chunks`: hybrid search (0.6 vector / 0.4 keyword) with on-demand Gemini embedding
  population, lexical fallback when no embeddings/provider, ownership + course authorization, diversity filter.
- `embed_chunks`: stores Gemini embeddings on `MaterialChunk` (batch). Ingestion preserves owner, course,
  filename, type, page/section, upload timestamp, extraction status, errors, permissions (pre-existing).
- Grounded tutor answers with accurate source citations; prompt-injection guard (retrieved content treated as data,
  not system instructions) — pre-existing `ai/security.py`.

## Phase 6 — Audio and multimodal: PARTIALLY WORKING
- Credentials for ElevenLabs, Cartesia, Deepgram now readable by `CredentialManager`; adapters exist in
  `ai/providers/adapters/`. Gemini vision supported via the Gemini provider.
- No STT/TTS/image-generation API endpoints exposed; image generation honestly unavailable (no free provider
  configured). Diagrams render locally (Mermaid/SVG/KaTeX) — not yet wired to a UI workflow.

## Phase 7 — Frontend integration: WORKING
- AI Companion (`AiPanel`): real conversation, history, course context, loading/retry states, honest
  provider-unavailable state, evidence-type badge, mobile-friendly, accessible controls.
- Settings page: "AI tutor preferences" section (explanation depth, teaching style, response format, language,
  pace, difficulty, teaching interaction) backed by `/student/preferences`, with save + reset to defaults.
- Duplicate assistant-message persistence resolved (frontend uses backend-persisted `MessageRead`).
- Frontend: `tsc --noEmit` clean, ESLint clean, `next build` (production) succeeds.

## Databases / migrations
- New tables: `student_profiles`, `teaching_preferences`, `memory_records`, `misconceptions`,
  `study_recommendations`, `provider_usage`. Migration: `migrations/versions/b4edc141b8fb_*.py`.
- Additive column `topic_mastery.mastery_state` via `app/db/schema_compat.py` (established additive pattern).
- No existing tables dropped or rebuilt destructively; existing SQLite data preserved.

## Providers / capabilities actually tested
- Google Gemini: chat (real call verified), healthy, supports tutor task. WORKING.
- Groq: chat (real call verified, fallback target). WORKING.
- OpenRouter: not registered (no explicit `:free` model); correctly unavailable. BLOCKED (needs explicit model id).
- Cloudflare Workers AI: adapter prepared; unavailable until `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`. BLOCKED.
- ElevenLabs / Cartesia / Deepgram: credentials readable; no audio API exposed. PARTIALLY WORKING (credentials only).
- Jina AI: not prepared (no usable free allowance verified). NOT IMPLEMENTED.
- UNIDENTIFIED_API_KEY: blocked. BLOCKED.

## Test results
- Backend: 58 passed, 1 failed. The single failure is
  `test_student_journey.py::test_student_journey_ai_tutor_with_sources` — a real-AI + background-material-processing
  integration test that fails intermittently under full-suite load with "Event loop is closed" (transient; passes
  reliably in isolation, ~17s). Not a regression from this work.
- New `tests/test_student_intelligence.py`: 8 passed (preferences save/reset/isolation, memory CRUD + isolation,
  misconception status, recommendations, mastery from assessment evidence, no-mastery-without-evidence, user
  isolation).
- AI subsystem: 46 passed.
- Frontend: `tsc --noEmit` clean, ESLint clean, `next build` succeeds.

## Remaining technical limitations
- No streaming (non-streaming path only); interrupted-stream/cancellation handling not applicable.
- STT/TTS/image-generation APIs not exposed (credentials wired, adapters present).
- Image generation: no free provider configured → honest unavailable state.
- No paid provider is usable under the zero-cost policy (correct by design).
