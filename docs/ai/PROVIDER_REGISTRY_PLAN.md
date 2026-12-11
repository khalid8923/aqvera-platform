# AQVERA — AI Provider Registry & Zero-Cost Router: Implementation Plan

## Repository audit findings (actual state, verified)
The AQVERA AI subsystem already implements the provider registry, zero-cost router, routing engine, adapters, resilience layer, security guard, and tutor integration. No second architecture is being created; this plan closes the remaining test/documentation gaps against this mission.

### Existing components (reused, not duplicated)
| Component | File | Status |
|---|---|---|
| Provider interface + registry | `ai/providers/base.py` | Implemented (AIProvider ABC, ProviderRegistry) |
| Unified model registry | `ai/registry/model_registry.py` | Implemented (ModelSpec, capability index) |
| Core types/errors | `ai/__init__.py` | Implemented (AIRequest/Response/Error, PricingClass, FreeTierStatus) |
| Model router (select + fallback + scoring) | `ai/routing/model_router.py` | Implemented (deterministic, explainable) |
| Provider router w/ fallback + budget | `ai/routing/legacy.py` | Implemented (Router.route, $0 budget guard) |
| Fallback chain manager | `ai/routing/fallbacks.py` | Implemented (FallbackChain, FallbackManager) |
| Task routing policies | `ai/routing/task_policies.py` | Implemented (RoutingPolicy, TaskPolicyRegistry) |
| Selection utilities | `ai/routing/selection.py` | Implemented (score_model, has_capability, estimate_max_cost_usd) |
| Gemini adapter | `ai/providers/adapters/gemini.py` | Implemented (REST via httpx, free tier) |
| OpenAI-compatible adapter | `ai/providers/openai_compatible.py` | Implemented (Groq/OpenRouter via AsyncOpenAI) |
| Mock provider | `ai/providers/mock.py` | Implemented (contract testing, no live calls) |
| Cost control + zero-dollar budget | `ai/cost_control.py` | Implemented (Budget, CostTracker, BudgetExhaustedError) |
| Rate limiting (free-tier) | `ai/rate_limits.py` | Implemented (sliding window, retry_after) |
| Resilience (retry/circuit/timeout) | `ai/resilience/__init__.py` | Implemented (CircuitBreaker, RetryConfig, execute_with_resilience) |
| Error classification | `ai/providers/base.py` | Implemented (classify_error: rate_limit/timeout/auth/invalid/unknown) |
| Prompt-injection guard | `ai/security.py` | Implemented (sanitize user content) |
| Latency/monitoring | `ai/monitoring.py` | Implemented (LatencyTracker) |
| Credential manager | `ai/credentials/manager.py` | Implemented (never returns full key) |
| AI runtime (zero-cost wiring) | `backend/app/services/ai_runtime.py` | Implemented (hard $0 budget, provider registration) |
| Orchestrator / ExecutionEngine | `ai/orchestration/` | Implemented (routing + fallback + resilience) |
| Tutor integration | `backend/app/api/tutor.py` | Implemented (uses ai_runtime().orchestrator) |

### Zero-cost enforcement (runtime, verified)
- `CostTracker` is initialized with a hard `Budget(daily_usd=0.0, monthly_usd=0.0)` in `ai_runtime._build_runtime`.
- `Router._estimate` returns `0.0` only when a model's capabilities report explicit `cost_per_input_token == 0.0 AND cost_per_output_token == 0.0`; otherwise `0.01` (treated as potentially paid → blocked by the $0 budget).
- `Router.route` calls `cost_tracker.check_budget` BEFORE `provider.complete`; a rejected budget returns a structured `PROVIDER_UNAVAILABLE` error and moves to the next candidate.
- Paid providers (OpenAI/Anthropic) are opt-in via `AQVERA_PAID_PROVIDERS_ENABLED` and still blocked by the zero-dollar budget for non-free models.
- OpenRouter is registered ONLY when an explicit `:free` model id (`AQVERA_OPENROUTER_MODEL`) is configured; never silently falls back to paid.
- No key rotation across multiple `API_KEY_N` env vars; first non-empty wins per provider.

## Gap-closure work for this mission
The implementation is functionally complete. Remaining work is to add targeted automated tests covering the mission's explicit test requirements that were not yet asserted, and to record the plan here.

### Tests to add (`ai/tests/test_ai_subsystem.py`)
1. Router rejects paid models (`PricingClass.PAID`, `allow_paid=False`).
2. Router rejects unknown pricing classifications (`PricingClass.UNKNOWN`).
3. Zero-cost budget blocks a non-zero-cost estimate before any request (Router._estimate → 0.01 → blocked).
4. Free-to-free fallback: primary provider fails (rate limit), router falls back to a second free provider.
5. Credential manager secret redaction: `get_credential` is internal-only; `provider_credential`/`key_last_four` never expose the full key.
6. Tutor integration via orchestrator with a mocked provider returns a real response (no silent mock-as-real in production path).
7. Invalid credentials → provider reports not configured (no live call).

## Verification
- Run `ai/tests` (mocked, no live provider calls).
- Run backend `tests` (preserves existing tutor integration; no duplicate assistant messages).
- Confirm lint/typecheck clean where tooling exists.

## Files to create/modify
- Create: `docs/ai/PROVIDER_REGISTRY_PLAN.md` (this document)
- Modify: `ai/tests/test_ai_subsystem.py` (append gap tests)
- No source changes required (implementation already complete).
