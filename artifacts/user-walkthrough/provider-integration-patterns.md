# AQVERA AI Provider Integration Patterns

**Date**: 2026-12-06
**Verified On**: 2026-12-06
**Purpose**: Document the integration patterns, fallback chains, and orchestration flow for AQVERA's AI provider system.

## Overview

AQVERA uses a layered provider integration pattern with the following characteristics:

- **Provider-agnostic types** (`AIRequest`, `AIResponse`, `Message`) are used throughout the core API.
- **Provider adapters** translate between AQVERA types and provider-specific formats.
- **Provider registry** holds registered adapters and selects among them based on task type, priority, and availability.
- **Router** implements fallback chains with budget checking and circuit breakers.
- **Execution engine** ties together resilience, retry, and circuit breaker logic.
- **Zero-cost enforcement** via hard budget and free-tier cost markers.

---

## 1. Provider Adapter Pattern

Each provider implements the `AIProvider` abstract base class with these required methods:

| Method | Description |
|--------|-------------|
| `provider_type` | Returns the `ProviderType` enum value (e.g., `ProviderType.GEMINI`) |
| `available_models` | Returns `list[ModelConfig]` with model names, capabilities, and `is_active` status |
| `is_healthy()` | Async check that the provider is reachable and configured |
| `complete(request: AIRequest) -> AIResponse` | Main completion generation |
| `supports_task(task_type: TaskType) -> bool` | Can this provider handle the task? |
| `capabilities_for(model: str) -> list[ModelCapability]` | Capabilities of a specific model |

### Translation Layer

Each adapter translates AQVERA types to provider format in `complete()`:

- **Messages**: `Message(role, content)` → `{"role": "user", "content": "..."}` (provider-specific)
- **Task type**: `TaskType.TUTOR_EXPLANATION` → used for model selection and routing
- **Temperature**: `float | None` → passed to provider's `create()` method
- **Max tokens**: `int | None` → passed as `max_tokens`
- **Structured output**: Not currently supported across all providers; future extension point

### Provider-Specific Adaptors in AQVERA

| Provider | Adapter File | Key Translation Details |
|----------|-------------|------------------------|
| Google Gemini | `ai/providers/gemini.py` | Gemini API uses `role: "user" | "model" | "function"`; content is single-string |
| OpenAI-compatible (OpenAI, Groq, OpenRouter, NVIDIA) | `ai/providers/openai_compatible.py` | Uses `AsyncOpenAI` client; standard OpenAI chat format |
| Anthropic | `ai/providers/anthropic.py` | Uses `AsyncAnthropic`; system message extracted separately |
| Cloudflare Workers AI | `ai/providers/cloudflare.py` | POST to `/accounts/{id}/ai/run/{model}`; JSON `{"text": [...]}` |
| Mock (testing) | `ai/providers/mock.py` | Deterministic canned responses based on last user message |

---

## 2. Provider Registry & Selection

The `ProviderRegistry` maintains registered providers and selects among them.

### Registration

```python
registry = ProviderRegistry()
provider = GeminiProvider(gemini_config)
registry.register(provider)  # keyed by provider.config.id
```

### Selection by Task Type

```python
def find_for_task(task_type: TaskType) -> list[AIProvider]:
    """Return active providers that support the task, ordered by priority."""
    eligible = [
        p for p in self.list_active()
        if p.supports_task(task_type)
    ]
    eligible.sort(key=lambda p: p.config.priority, reverse=True)
    return eligible
```

### Priority Ordering

Higher priority = selected first. The default integration order is:

| Priority | Provider | Use Case |
|----------|----------|----------|
| 100 | Google Gemini | Primary chat + embeddings |
| 80 | Groq | Secondary chat + Whisper STT |
| 70 | Cloudflare Workers AI | Embeddings + STT (free neurons) |
| 60 | OpenRouter `:free` models | Free model fallback |
| 40 | Local Ollama | Last resort (local only) |
| 10 | OpenAI-compatible (paid, opt-in) | Paid only with explicit opt-in |
| 10 | Anthropic (paid, opt-in) | Paid only with explicit opt-in |

### Fallback Chain

The `Router.route()` method implements a fallback chain:

1. Get eligible candidates for the task type
2. If `preferred_provider` is specified, move it to front
3. For each candidate:
   - Resolve model (fall back to default/first active)
   - Check budget (zero-dollar ceiling + free-tier costs)
   - Call `provider.complete()` 
   - If success (`response.error is None`), return response
   - If error is non-retryable (`INVALID_REQUEST`, `UNSUPPORTED_CAPABILITY`), stop trying fallbacks for this error class
   - If error is retryable, continue to next candidate
4. If all candidates fail, return response with error

### Circuit Breaker

Each provider has a per-provider circuit breaker (`_consecutive_failures` → `_circuit_open`). When failures >= `max_retries`:

- Circuit opens → all subsequent `complete()` calls return `provider_unavailable` immediately
- Circuit resets on success (`mark_success()`)
- Circuit can be manually reset for testing

---

## 3. Routing & Budget Enforcement

The `Router` class coordinates request routing with these steps:

### 1. Candidate Selection

```python
candidates = self._candidates(task_type, preferred_provider)
```

- Calls `registry.find_for_task(task_type)` to get active providers supporting the task
- If `preferred_provider` is specified, removes it from its current position and inserts at index 0 (if it supports the task)

### 2. Budget Check (Before Any API Call)

```python
estimated = self._estimate(provider, task_type, resolved_model)
allowed, reason = self.cost_tracker.check_budget(
    provider.config.id, resolved_model, task_type, estimated, user_id,
)
if not allowed:
    # Budget exceeded → skip this provider
    continue
```

### 3. `_estimate()` Logic

```python
def _estimate(self, provider, task_type, model):
    for capability in provider.capabilities_for(model):
        input_cost = capability.cost_per_input_token
        output_cost = capability.cost_per_output_token
        if input_cost == 0.0 and output_cost == 0.0:
            return 0.0  # Free tier
    return 0.01  # Anything else: treat as potentially paid, zero budget blocks it
```

**Key point**: Free-tier models explicitly report `cost_per_input_token=0.0` and `cost_per_output_token=0.0` in their `ModelCapability`. Anything without these zero costs is treated as potentially paid, and the zero-dollar budget blocks it.

### 4. API Call & Error Handling

```python
response = await provider.complete(provider_request)
if response.error is None:
    return response  # Success!

last_error = response.error
# Circuit-break non-retryable errors immediately
if response.error.category in (
    AIErrorCategory.INVALID_REQUEST,
    AIErrorCategory.UNSUPPORTED_CAPABILITY,
):
    continue  # Skip to next provider (retryable path)
# For retryable errors, try the next provider as fallback
```

### 5. Final Fallback

If all candidates are exhausted:

```python
return AIResponse(
    content=None,
    structured_output=None,
    usage=AIUsage(),
    cost_estimate=None,
    latency_ms=0,
    provider=request.provider or "none",
    model=request.model,
    finish_reason=None,
    error=last_error or AIError(
        category=AIErrorCategory.PROVIDER_UNAVAILABLE,
        message="No provider available for task",
        retryable=False,
    ),
)
```

---

## 4. Execution Engine Resilience

The `ExecutionEngine` adds resilience patterns on top of the router:

### Retry Logic

```python
response = await execute_with_resilience(
    lambda: provider.complete(request),
    retry_config=RetryConfig(max_retries=3),
    circuit=circuit,
    timeout_ms=timeout_ms,
    is_retryable_fn=is_retryable,
)
```

- Retries up to 3 times on retryable errors
- Circuit breaker prevents retries when open
- Timeout prevents hanging requests

### Resilience `is_retryable` Function

```python
def is_retryable(error: AIError) -> bool:
    """Return True if the error is retryable."""
    return error.retryable  # Set by the provider or error classifier
```

### Per-Provider Circuit Breakers

```python
self._circuits: dict[str, CircuitBreaker] = {}

def _circuit_for(self, provider_id: str) -> CircuitBreaker:
    if provider_id not in self._circuits:
        self._circuits[provider_id] = CircuitBreaker()
    return self._circuits[provider_id]
```

Each `CircuitBreaker` tracks state and allows/denies requests based on failure count and open/closed state.

---

## 5. Orchestration Layer

The `Orchestrator` (in `ai/orchestration/legacy.py`) is the high-level API:

```python
orchestrator = Orchestrator(router)
response = await orchestrator.generate(
    task_type=TaskType.TUTOR_EXPLANATION,
    messages=[Message(role="user", content="...")],
    model="auto",
    user_id="123",
    temperature=0.3,
    max_tokens=1024,
)
```

### What the Orchestrator Does

1. Sanitizes messages for prompt injection
2. Builds `AIRequest` with sanitized messages
3. Delegates to `router.route()` for provider selection and completion
4. Returns normalized `AIResponse`

### What the Orchestrator Does NOT Do

- Provider implementation details (delegated to adapters)
- Database operations (conversation persistence is separate)
- Business logic (teaching methodology is in `ai/tutoring.py`)

---

## 6. Zero-Cost Enforcement Summary

The zero-cost guarantee is enforced through **three independent mechanisms**:

### Mechanism 1: Free-Tier Cost Markers

During model registration (`_register_provider_models()`), each model's capabilities are inspected:

```python
if (capability.cost_per_input_token == 0.0
    and capability.cost_per_output_token == 0.0):
    is_free = True
```

Only models with explicit zero costs are marked `pricing_class=PricingClass.FREE` and `free_tier_status=FreeTierStatus.PERMANENT`.

### Mechanism 2: Hard Zero-Dollar Budget

```python
cost_tracker = CostTracker()
cost_tracker.add_budget(Budget(daily_usd=0.0, monthly_usd=0.0))
```

The `CostTracker.check_budget()` method rejects any request with `estimated_cost_usd > 0` when the budget is `0.0`. This runs **before** any API call.

### Mechanism 3: Router `_estimate()` Short-Circuit

The router's `_estimate()` method returns `0.0` for free-tier models and `0.01` for anything else. The `0.01` value causes the budget check to fail (since `0 + 0.01 > 0.0`), preventing the request from being sent.

**Result**: Even if a model's capabilities are misconfigured, the router + budget check provides defense-in-depth against paid requests.

---

## 7. Integration Patterns for New Providers

### Adding a New Provider Adapter

1. **Create adapter file** in `ai/providers/` following the existing pattern
2. **Implement `AIProvider`** abstract methods: `provider_type`, `available_models`, `is_healthy()`, `complete()`, `supports_task()`, `capabilities_for()`
3. **Register model capabilities** with correct `cost_per_input_token` and `cost_per_output_token` values
4. **Add env var** to `CredentialManager.ENV_VAR_MAP` in `ai/credentials/manager.py`
5. **Add fingerprint key** to `_FINGERPRINT_KEYS` in `ai_runtime.py` (if runtime re-build on config change)
6. **Add priority** in `_build_runtime()` (typically based on capability tier)
7. **Run tests**: `pytest ai/tests/test_ai_platform.py -v`

### Configuring via Environment

```bash
# Example: Add Gemini configuration
export AQVERA_GOOGLE_GEMINI_API_KEY="your-key-here"
export AQVERA_GEMINI_MODEL="gemini-1.5-flash"

# The runtime will auto-detect and register the provider
# No code changes needed beyond the env vars
```

### Adding a New Provider to the Runtime

1. Edit `_build_runtime()` in `backend/app/services/ai_runtime.py`
2. Follow the existing provider block pattern (Gemini → Groq → OpenRouter → Cloudflare → Ollama → Paid)
3. Add the provider's credential check, config, and registration
4. Add model registration via `_register_provider_models()`
5. Add to `chat_priority` and/or `embedding_priority` tuples
6. Add to `_FINGERPRINT_KEYS` if environment fingerprinting should trigger re-build

### Fallback Strategies

- **Primary → Secondary → Tertiary**: Set appropriate priorities (100 → 80 → 60 → 40)
- **Task-type routing**: Different tasks may have different eligible providers
- **Embedding vs. Chat**: Embedding provider can be separate from chat provider (Gemini for both, or Cloudflare for embeddings only)
- **No live provider**: `MockProvider` is auto-registered when no credentials are present; frontend `ai-status` reports `configured: false`

---

## Research Summary

| Pattern | Status |
|---------|--------|
| Provider-agnostic types (`AIRequest`, `AIResponse`) | ✅ Implemented |
| Provider adapter interface (`AIProvider`) | ✅ Implemented (5+ adapters) |
| Provider registry with priority selection | ✅ Implemented |
| Router with fallback chains + budget checking | ✅ Implemented |
| Circuit breaker per provider | ✅ Implemented |
| Execution engine with retry + resilience | ✅ Implemented |
| Zero-cost enforcement (free-tier markers + hard budget) | ✅ Implemented |
| MockProvider for offline testing | ✅ Implemented |
| Credential sourcing from env vars only | ✅ Implemented |
| Safe configuration (no hardcoded keys, no logging of secrets) | ✅ Implemented |

**Overall**: The provider integration architecture is complete and functional. The remaining work is configuring at least one live provider (recommended: Google Gemini) and verifying end-to-end workflows.

---

## Next Steps

1. **Configure a primary provider** (Google Gemini recommended — see `zero-cost-provider-research.md`)
2. **Verify end-to-end tutor flow** with source-grounded Q&A
3. **Improve embedding retrieval** (see `retrieval.py` and `embed_chunks()`)
4. **Add student context integration** in tutor prompts (see `student_context.py`)
5. **Write end-to-end tests** covering conversation persistence + AI generation
6. **Update Feature Registry** (`artifacts/full-transformation/FEATURE_REGISTRY.md`) as features become WORKING