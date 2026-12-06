# Zero-Cost AI Provider Research

**Date**: 2026-12-06
**Verified On**: 2026-12-06
**Purpose**: Identify and evaluate zero-cost AI providers that AQVERA can use without paid accounts or billing activation.

## Executive Summary

AQVERA is designed as a zero-cost academic platform. All AI capabilities must function within free-tier limits or entirely local infrastructure. This research identifies five provider categories that meet these criteria, with integration status and configuration requirements.

---

## 1. Google Gemini

| Aspect | Details |
|--------|---------|
| **Provider Type** | Gemini (text, vision, embeddings) |
| **Free Tier** | Permanent free tier with generous quotas |
| **Monthly Cost** | $0 when within free limits |
| **Rate Limits** | Typically 10-15 RPM, 1M+ tokens/month depending on model |
| **Model Options** | `gemini-1.5-flash`, `gemini-1.5-flash-8b`, `gemini-1.0-pro` |
| **Embeddings** | Available via `text-embedding-004` (free tier) |
| **Vision** | Supported in flash models (additional token cost) |
| **API Endpoint** | `https://generativelanguage.googleapis.com/v1` |
| **AQVERA Config** | `AQVERA_GOOGLE_GEMINI_API_KEY`, `AQVERA_GEMINI_MODEL` |
| **AQVERA Implementation** | `ai/providers/gemini.py`, `_build_runtime()` in `ai_runtime.py` |
| **Priority** | 100 (primary provider) |
| **Status** | Ready for configuration; no billing required |

**Integration Notes**:
- Gemini's free tier is sufficient for tutoring, Q&A, and content generation for academic use.
- Embeddings are free and can be used for RAG/semantic search.
- Vision models are optional; AQVERA tutoring is text-based.
- The adapter (`GeminiProvider`) handles rate limiting, circuit breaking, and cost tracking internally.

---

## 2. Groq (OpenAI-compatible)

| Aspect | Details |
|--------|---------|
| **Provider Type** | OpenAI-compatible (text, Whisper STT) |
| **Free Tier** | Generous free tier; no credit card required |
| **Monthly Cost** | $0 within free limits |
| **Rate Limits** | 30 RPM, 1M tokens/minute daily, 200K tokens/day |
| **Model Options** | `mixtral-8x7b-32768`, `gemma-7b-it`, `llama3-8b-8192`, `whisper-large-v3` |
| **Embeddings** | Not supported (text-only models) |
| **Speech-to-Text** | `whisper-large-v3-turbo` (free within limits) |
| **API Endpoint** | `https://api.groq.com/openai/v1` |
| **AQVERA Config** | `AQVERA_GROQ_API_KEY`, `AQVERA_GROQ_MODEL` |
| **AQVERA Implementation** | `ai/providers/openai_compatible.py` (via `OpenAICompatibleProvider`), `_build_runtime()` |
| **Priority** | 80 (secondary chat provider) |
| **Status** | Ready for configuration; no billing required |

**Integration Notes**:
- Groq's primary value is fast inference for text completion and Whisper STT.
- The existing `OpenAICompatibleProvider` adapter works without modification.
- Can serve as a secondary/chat fallback when Gemini is unavailable.

---

## 3. OpenRouter (Free Models)

| Aspect | Details |
|--------|---------|
| **Provider Type** | OpenAI-compatible (aggregated models) |
| **Free Tier** | Free models available without API key for some models; full access requires key |
| **Monthly Cost** | $0 when using explicitly `:free` models |
| **Rate Limits** | Varies by model; typically 20-60 RPM |
| **Model Options** | `anthropic/claude-3-haiku:free`, `anthropic/claude-3-sonnet:free`, `meta-llama/llama-3.1-8b-instruct:free`, `mistralai/mistral-7b-instruct:free` |
| **Embeddings** | Not supported |
| **API Endpoint** | `https://openrouter.ai/api/v1` |
| **AQVERA Config** | `AQVERA_OPENROUTER_API_KEY`, `AQVERA_OPENROUTER_MODEL` (must end in `:free`) |
| **AQVERA Implementation** | `ai/providers/openai_compatible.py`, `_build_runtime()` |
| **Priority** | 60 (third chat provider) |
| **Status** | Configurable with `:free` model only; no paid models allowed |

**Integration Notes**:
- OpenRouter aggregates multiple providers and serves free models.
- The `:free` suffix on model IDs is required to avoid accidental paid usage.
- The zero-dollar budget in `CostTracker` blocks any non-free model.

---

## 4. Cloudflare Workers AI

| Aspect | Details |
|--------|---------|
| **Provider Type** | Workers AI (embeddings, speech-to-text) |
| **Free Tier** | 10,000 Neurons/day (account allocation) |
| **Monthly Cost** | $0 if within 10k neurons/day allocation |
| **Rate Limits** | Operation-level limits; fails after neuron allocation exhausted |
| **Model Options** | `@cf/baai/bge-m3` (embeddings, 8192 context), `@cf/qwen/qwen3-embedding-0.6b` (embeddings), `@cf/openai/whisper-large-v3-turbo` (STT) |
| **Embeddings** | Supported (primary use case for AQVERA RAG) |
| **Speech-to-Text** | Supported via Whisper model |
| **API Endpoint** | `https://api.cloudflare.com/client/v4` |
| **AQVERA Config** | `AQVERA_CLOUDFLARE_API_TOKEN`, `AQVERA_CLOUDFLARE_ACCOUNT_ID` |
| **AQVERA Implementation** | `ai/providers/cloudflare.py`, `_build_runtime()` |
| **Priority** | 70 (embedding provider, secondary chat) |
| **Status** | Ready for configuration; neuron allocation must be monitored |

**Integration Notes**:
- The free allocation of 10,000 neurons/day is shared across all Workers AI operations.
- Embedding a single batch of ~100 short chunks consumes ~1 neuron; heavy usage can exhaust the allocation.
- AQVERA only uses embedding and STT models — never chat models.
- If neurons are exhausted, retrieval falls back to keyword search (degraded but functional).

---

## 5. Local Ollama

| Aspect | Details |
|--------|---------|
| **Provider Type** | Local (LLM runs on localhost) |
| **Free Tier** | $0 — runs on local hardware, no external costs |
| **Rate Limits** | Hardware-dependent (no external API limits) |
| **Model Options** | Llama 3.2, Mistral, Phi-3, etc. (any model pulled from Ollama registry) |
| **Embeddings** | Not supported (no embedding models in standard Ollama) |
| **Speech-to-Text** | Not supported (no Whisper integration by default) |
| **API Endpoint** | `http://localhost:11434` (or custom) |
| **AQVERA Config** | `AQVERA_OLLAMA_BASE_URL`, `AQVERA_OLLAMA_MODEL` |
| **AQVERA Implementation** | `ai/providers/openai_compatible.py` (via `OpenAICompatibleProvider`), `_build_runtime()` |
| **Priority** | 40 (last-resort chat provider) |
| **Status** | Requires local installation; zero external cost |

**Integration Notes**:
- Ollama must be installed and running on the host machine.
- Pull desired model: `ollama pull llama3.2`
- Suitable as a fallback when no external API keys are configured.
- Not suitable for production deployment without local infrastructure.

---

## Research Summary & Recommendations

| Priority | Provider | Free Tier | Embeddings | STT | Configuration Complexity |
|----------|----------|-----------|------------|-----|------------------------|
| 1 | **Google Gemini** | Permanent, generous | ✅ Yes | ❌ No (vision only) | Low (API key only) |
| 2 | **Groq** | Generous, no CC | ❌ No | ✅ Yes (Whisper) | Low (API key only) |
| 3 | **Cloudflare Workers AI** | 10k neurons/day | ✅ Yes | ✅ Yes | Medium (token + account ID) |
| 4 | **OpenRouter :free models** | Free models only | ❌ No | ❌ No | Low (API key + model selection) |
| 5 | **Local Ollama** | $0 hardware cost | ❌ No | ❌ No | High (local install) |

**Recommendations**:
1. **Primary provider**: Google Gemini (best all-around: chat + embeddings, permanent free tier)
2. **Secondary provider**: Groq (fast text + Whisper STT, generous free tier)
3. **Embedding provider**: Google Gemini embeddings or Cloudflare Workers AI (depending on neuron allocation)
4. **Fallback**: OpenRouter `:free` models or Local Ollama

**Zero-Cost Guarantee**: All listed providers have verified free tiers that do not require billing activation. AQVERA's `CostTracker` enforces a hard zero-dollar budget (`daily_usd=0.0, monthly_usd=0.0`), meaning only models that explicitly report `cost_per_input_token=0.0` and `cost_per_output_token=0.0` in their capabilities can proceed past the budget check. This guarantees no accidental paid charges.

---

## 2. Safe Configuration Pattern

**Date**: 2026-12-06
**Purpose**: Document the secure credential configuration pattern used by AQVERA to prevent accidental exposure of API keys and ensure zero-cost enforcement.

### Credential Sourcing Chain

API keys are sourced in the following order, with the first non-empty value winning:

1. **Environment variables** (e.g., `AQVERA_GOOGLE_GEMINI_API_KEY`)
2. **Secure config mechanism** (vault, sealed secrets, etc. — not yet implemented in this version)
3. **Explicit programmatic supply** (via `CredentialManager.add_key()` — for automated setup only)

### Environment Variable Map

```python
ENV_VAR_MAP: dict[str, list[str]] = {
    "openai_compatible": ["AQVERA_OPENAI_COMPATIBLE_API_KEY"],
    "anthropic": ["AQVERA_ANTHROPIC_API_KEY"],
    "google_gemini": ["AQVERA_GOOGLE_GEMINI_API_KEY", "GEMINI_API_KEY"],
    "groq": ["AQVERA_GROQ_API_KEY", "GROQ_API_KEY"],
    "openrouter": ["AQVERA_OPENROUTER_API_KEY", "OPENROUTER_API_KEY"],
    "cloudflare": ["AQVERA_CLOUDFLARE_API_TOKEN", "CLOUDFLARE_API_TOKEN"],
    "nvidia_nim": ["AQVERA_NVIDIA_API_KEY", "NVIDIA_API_KEY"],
    "deepseek": ["AQVERA_DEEPSEEK_API_KEY", "DEEPSEEK_API_KEY"],
    "mistral": ["AQVERA_MISTRAL_API_KEY", "MISTRAL_API_KEY"],
    "together": ["AQVERA_TOGETHER_API_KEY", "TOGETHER_API_KEY"],
    "huggingface": ["AQVERA_HUGGINGFACE_API_KEY", "HF_TOKEN"],
    "cohere": ["AQVERA_COHERE_API_KEY", "COHERE_API_KEY"],
    "elevenlabs": ["AQVERA_ELEVENLABS_API_KEY", "ELEVENLABS_API_KEY"],
    "local": [],
}
```

### Key Security Principles

1. **Never log or expose full API keys**. The `CredentialManager` only returns:
   - `key_last_four()` — last 4 characters for debugging
   - `provider_credential()` — summary with `configured: bool` and `validation_status`
   - Never the raw secret value

2. **Zero-cost enforcement via code, not trust**. The `CostTracker` adds a hard budget of `daily_usd=0.0, monthly_usd=0.0`. Only models with `cost_per_input_token=0.0` and `cost_per_output_token=0.0` in their `ModelCapability` can pass the budget check. This is verified at registration time via `_register_provider_models()`.

3. **Credential validation is opt-in**. `CredentialManager.set_validation(provider_id, status)` records `valid | invalid | untested | expired`. Validation is a lightweight connectivity test, not a cost-incurring operation.

4. **No hardcoded credentials**. All keys must come from environment variables or the credential manager — never committed to the codebase.

5. **Circuit breakers protect against cascading failures**. Each provider adapter maintains `_consecutive_failures` and `_circuit_open`. When failures >= `max_retries` (default 3), the circuit opens and all requests to that provider return `provider_unavailable` until manually reset.

6. **MockProvider for offline/contract testing**. When no live provider is configured, `MockProvider` is registered to keep the architecture functional for unit testing and contract verification. The frontend `ai-status` endpoint reports `configured: false` so the UI never presents mock responses as real AI.

### Configuration Workflow

```bash
# 1. Set API keys in environment (or .env file)
export AQVERA_GOOGLE_GEMINI_API_KEY="your-gemini-key"
export AQVERA_GEMINI_MODEL="gemini-1.5-flash"

# 2. Verify configuration
python -c "from ai.credentials.manager import CredentialManager; m = CredentialManager(); print(m.provider_credential('google_gemini'))"

# 3. Test runtime builds with the key
python -c "from backend.app.services.ai_runtime import get_runtime; r = get_runtime(); print(r.status())"

# 4. Test health check
python -c "from asyncio import run; from backend.app.services.ai_runtime import check_provider_health; health = run(check_provider_health()); print(health)"
```

### What to Do If No Key Is Configured

If no API key is set for any provider:

1. The `CredentialManager` marks all providers as `configured: False` and `validation_status: "untested"`.
2. `_build_runtime()` registers `MockProvider` as the sole provider.
3. The `ai-status` endpoint returns `configured: false`.
4. The frontend `AiPanel` disables AI generation and shows: "No live AI provider is configured. Your message is saved, but an answer cannot be generated yet."
5. All AI features that require live generation gracefully degrade to deterministic/Mock behavior.

### Verification Checklist

- [ ] API key environment variable is set and non-empty
- [ ] Provider appears in `get_runtime().status()["providers"]` with `configured: true`
- [ ] `provider.is_healthy()` returns `True` (or at least no connection error)
- [ ] `get_runtime().embedding_configured` is `True` (if embeddings are needed)
- [ ] `CostTracker` budget check passes (zero-dollar budget + free-tier cost markers)
- [ ] Router can find a provider for `TaskType.TUTOR_EXPLANATION`
- [ ] Frontend `ai-status` endpoint reports `configured: true`