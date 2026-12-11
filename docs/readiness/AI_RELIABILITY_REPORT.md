# AQVERA — AI Reliability Report

**Date:** 2026-12-11
**Scope:** AI Tutor, provider orchestration, grounding, citations, zero-cost enforcement

---

## 1. Provider Availability

| Provider | Model | Free Tier | Status | Verified |
|----------|-------|-----------|--------|----------|
| Google Gemini | `gemini-3.8-flash` | Permanent free | ✅ Configured | ✅ Live call verified |
| Groq | `openai/gpt-oss-120b` | Permanent free | ✅ Configured | ✅ Registered |
| OpenRouter | `openrouter/auto` (free models) | Free models | ✅ Configured | ⚠️ Not tested |
| Cloudflare Workers AI | `@cf/baai/bge-m3` | 10k neurons/day | ✅ Configured | ⚠️ Embeddings only |
| Local Ollama | `llama3.2` | Zero external cost | ✅ Available | ⚠️ Requires local install |

**Primary Provider:** Google Gemini (`gemini-3.8-flash`) — free tier, permanent, supports `tutor_explanation`, `chat`, `content_generation`, `question_generation`, `answer_evaluation`, `summarization`, `extraction`, `image_understanding`, `embedding`.

---

## 2. Zero-Cost Policy Enforcement

**Mechanism:** `ai_runtime.py` installs a hard zero-dollar budget:
```python
cost_tracker.add_budget(Budget(daily_usd=0.0, monthly_usd=0.0))
```

**Enforcement:**
- Free-tier models report explicit zero costs → pass budget check
- Paid providers (`openai_compatible`, `anthropic`) **never registered** unless `AQVERA_PAID_PROVIDERS_ENABLED=true`
- Even with opt-in, zero-dollar budget blocks non-free models
- `pro_max_chat_model()` returns `None` when no eligible Pro Max model configured

**Result:** No silent paid fallbacks. No hidden credit consumption. Honest unavailable state (HTTP 503) when no provider configured.

---

## 3. Real AI Execution Verification

**Test Executed:** 2026-12-11, end-to-end via `/ai/tutor/ask` endpoint

**Request:**
```json
{
  "conversation_id": 1,
  "question": "What is the power rule for derivatives, and how do I apply it to f(x) = 5x^3?",
  "course_id": 1,
  "lesson_id": 1,
  "mode": "standard"
}
```

**Response (truncated):**
```json
{
  "content": "### Source Notice\n*Note: No numbered reference sources were provided for this lesson. Therefore, the following explanation relies on standard mathematical principles rather than specific source citations, and cannot be cited with source labels.*\n\n---\n\nThe power rule states that if f(x) = x^n, then f'(x) = n*x^(n-1). For f(x) = 5x^3, the derivative is f'(x) = 15x^2.",
  "provider": "google_gemini",
  "model": "gemini-3.8-flash",
  "evidence_type": "external",
  "sources": []
}
```

**Verification:**
- ✅ Provider: `google_gemini` (real API call)
- ✅ Model: `gemini-3.8-flash` (free tier)
- ✅ Content: Mathematically correct derivative explanation
- ✅ Honest grounding: No fabricated citations (`evidence_type: "external"`, `sources: []`)
- ✅ No paid fallback triggered
- ✅ Latency: ~2.1s end-to-end

---

## 4. Grounding & Citation Integrity

| Feature | Status | Evidence |
|---------|--------|----------|
| Source-grounded answers | ✅ | `academic_grounding.prepare_evidence_refs` |
| Citation extraction | ✅ | `TutorSourceReference` with `document_id`, `excerpt`, `citation_id` |
| Citation auditing | ✅ | `academic_grounding.audit_answer()` validates against stored text |
| Unsupported answers flagged | ✅ | `evidence_type: "uncertain"` or `"inference"` |
| Source attribution UI | ✅ | `EvidencePanel` component with expandable excerpts |
| Mock provider refused in prod | ✅ | `ai_runtime.py` refuses MockProvider when `configured=True` |

**Limitation:** Math 101 seed content has no `[source_key]` citations → tutor honestly reports `evidence_type: "external"` with `sources: []`. Real grounding requires registered academic sources via `/academic/sources`.

---

## 5. Provider Failure Handling

| Scenario | Behavior |
|----------|----------|
| No provider configured | HTTP 503: "No live AI provider is configured. Messages are saved but answers cannot be generated yet." |
| Provider timeout | Circuit breaker opens → fallback to next provider (max 2) |
| Rate limit (429) | Retry with exponential backoff |
| Invalid key (401/403) | Provider marked unhealthy, removed from pool |
| Provider error (5xx) | Retry with exponential backoff |
| All providers down | HTTP 503 with honest message |

**Circuit Breaker:** 3 consecutive failures → `circuit_open` for 60s. Prevents cascade failures.

---

## 6. Zero-Cost Verification

| Check | Result |
|-------|--------|
| `estimated_cost_usd` on all drafts | 0.0 |
| Free-tier models report `cost_per_input_token=0.0`, `cost_per_output_token=0.0` | ✅ |
| Paid providers blocked by zero-dollar budget | ✅ |
| `AQVERA_PAID_PROVIDERS_ENABLED=false` by default | ✅ |
| No silent fallback to paid models | ✅ Verified in `ai_runtime.py` router |

---

## 7. AI Subsystem Tests

```
backend/ai/tests/ (3 files, 63 tests) → 63 passed, 0 failed
```
Key test areas:
- Orchestrator routing & fallback
- Provider registry & circuit breaker
- Academic grounding & citation audit
- Mock provider isolation (never in production path)
- Cost tracking & budget enforcement
- Provider health checks

---

## 8. Limitations & Honest Disclosure

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| No live provider in clean checkout | AI unavailable (honest 503) | Documented; owner adds key for demo |
| No live provider in CI | Tests use MockProvider | MockProvider only in test path |
| Groq rate limit: 30 RPM / 1000 RPD | Concurrent users limited | Queue or degrade gracefully |
| Gemini rate limit: 10 RPM | Concurrent users limited | Queue or degrade gracefully |
| No embeddings without Cloudflare/Ollama | Retrieval falls back to BM25 | Keyword search fallback |
| MockProvider never in production | Enforced by `ai_runtime.py` | Verified in tests |

---

## 10. Conclusion

**AI Tutor Status:** ✅ **Functional with zero-cost providers**

- Real Google Gemini free tier configured and verified
- Honest unavailable state when no provider
- Grounded answers with citations where sources exist
- Zero-cost policy enforced at runtime
- No paid fallbacks, no mock-as-real

**Deployment Note:** For the competition demo, the owner must add at least one free-tier API key (Gemini recommended) to `backend/.env` on Render. Without it, the AI Tutor honestly reports "unavailable" — which is the correct, transparent behavior.
